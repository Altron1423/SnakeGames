import ipaddress
import json
import struct
from pathlib import Path

from libs import Version, loger
from libs.dtos import AddressConnectDTO
from socket import (
    socket, AF_INET, SOCK_DGRAM
)

class AddressChecker:
    """Loads the user's saved server IP addresses."""
    path = Path.cwd() / "servers.txt"

    def start(self) -> list[AddressConnectDTO]:
        if not self.path.exists():
            self.path.touch()

        addresses: list[AddressConnectDTO] = []
        seen: set[str] = set()
        with self.path.open("r", encoding="utf-8-sig") as file:
            for line in file:
                ip = line.strip()
                if not ip or ip in seen:
                    continue
                try:
                    ipaddress.IPv4Address(ip)
                except ipaddress.AddressValueError:
                    continue
                seen.add(ip)
                addresses.append(AddressConnectDTO(ip=ip))

        return addresses

class SocConnector:
    """Base class for socket communication.

    Attributes:
        ad_checker (AddressChecker): Checker for local network.
        game_version (Version): Version of the game.
        LOCALHOST (str): The local IP address.
        main_socket (socket | None): The main socket used for connection.
        server_port (int): The port for the server.
        testing_server_message (str): Message to test server presence.
        true_server_testing (str): Successful server test response.
        drop_connect (str): Message for dropping connection.
        join_in_game_message (str): Message for joining game.
        true_join_game (str): Successful join response.
        false_join_game (str): Failed join response.
        game_status_message (str): Message key for game status.
        server_close (str): Message for closing the server.
    """
    ad_checker: AddressChecker
    game_version: Version
    LOCALHOST: str
    main_socket: socket | None = None
    server_port: int = 10000
    testing_server_message: str = "WAY_IC"
    true_server_testing: str = "YIS"
    drop_connect: str = "COM_DROP"
    join_in_game_message: str = "COM_JOIN"
    true_join_game: str = "JOIN_TRUE"
    false_join_game: str = "JOIN_FALSE"
    game_status_message: str = "GAME_STATUS"
    server_close: str = "CLOSE"
    get_server_assets: str = "GetServerAssets"
    server_assets: str = "ServerAssets"
    request_download_assets: str = "RequestDownloadAssets"
    data_for_download_assets: str = "DataForDownloadAssets"
    buffer: dict[socket, bytearray]

    def __init__(self, version: Version):
        """Initializes the SocConnector.

        Args:
            version (Version): The version of the game.
        """
        self.game_version = version
        self.LOCALHOST = self.local_ipv4()
        self.ad_checker = AddressChecker()
        self.buffer = {}

    @staticmethod
    def local_ipv4():
        """Gets the local IPv4 address.

        Returns:
            str: The local IPv4 address.
        """
        s = socket(AF_INET, SOCK_DGRAM)
        try:
            # connect() на UDP не отправляет пакеты — только выбирает маршрут
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
        finally:
            s.close()

    def close(self):
        """Closes the main socket."""
        if self.main_socket is not None:
            self.main_socket.close()
            self.main_socket = None

    @staticmethod
    def decode_message(raw_message: bytes | str, string:bool=False):
        """Decodes a message.

        Args:
            raw_message (bytes | str): The raw message.
            string (bool): Whether to return as string.

        Returns:
            str | dict | None: Decoded message or None if failed.
        """
        if type(raw_message) == bytes:
            raw_message = raw_message.decode()
        # loger.log(f"{raw_message=}")
        # last = raw_message.find(">")
        last = -1
        if len(raw_message) and raw_message[0] == '<' and raw_message[last] == '>':
            message = raw_message[1:last]
            try:
                return json.loads(message)
            except json.decoder.JSONDecodeError as e:
                if string:
                    return message
            return None
        else:
            return None

    def __send__(self, message: str | dict) -> None:
        """Sends a message via the socket.

        Args:
            message (str | dict): Message to send.
        """
        if self.main_socket is None:
            return
        if type(message) == dict:
            message = json.dumps(message)

        payload = f"<{message}>".encode()
        header = struct.pack(">I", len(payload))
        self.main_socket.sendall(header + payload)
        # self.main_socket.sendall(f"<{message}>".encode())

    def _recv_exact(self, n: int, conn: socket) -> bytes:
        """Прочитать ровно n байт из сокета (дочитывая кусками)."""
        b = self.buffer.get(conn)
        if b is None:
            b = self.buffer[conn] = bytearray()
        while len(b) < n:
            chunk = conn.recv(4096)
            if not chunk:
                raise ConnectionError("socket closed")
            b.extend(chunk)
        data = bytes(b[:n])
        del b[:n]
        return data

    def __receive__(self, conn: socket) -> bytes:
        header = self._recv_exact(4, conn)
        (length,) = struct.unpack(">I", header)
        return self._recv_exact(length, conn)
