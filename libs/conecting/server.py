import asyncio
from typing import Any, Generator, Callable
import json
import struct

from libs import loger, GameDataToClientMapper, GameDataToClientDTO

from libs.dtos import (
    ConnectServerDTO, ConnectClientDTO,
    GameDataToServerDTO,  
)
from libs.mappers import (
    ConnectServerMapper,
    ConnectClientMapper,
    GameDataToServerMapper
)
from libs.loaders import Loader
from file_server.secure.create_token import CreateToken
from . import SocConnector, User
from socket import (
    socket,
    AF_INET, SOCK_STREAM, IPPROTO_TCP, TCP_NODELAY
)


class ServerConnector(SocConnector):
    """Server-side socket connector.

    Attributes:
        access_external_connections (bool): Whether to accept external connections.
        local_user (User): The local player/user.
        users (list[User]): List of connected users.
        external_connections (list[socket]): List of sockets for external connections.
        current_users (list[tuple[str | socket, User]]): List of current user connections and User objects.
        connect_player (Callable[[str], Any]): Callback for when a player connects.
        disconnect_player (Callable[[str], Any]): Callback for when a player disconnects.
        local_send_to_server_message (bytes): Message buffer for local-to-server communication.
        local_send_to_client_message (bytes): Message buffer for server-to-client communication.
    """
    access_external_connections: bool = False
    local_user: User
    save_name: str
    users: list[User]

    external_connections: list[socket]
    current_users: list[tuple[str | socket, User]]

    connect_player: Callable[[str], Any]
    disconnect_player: Callable[[str], Any]

    local_send_to_server_message: bytes
    local_send_to_client_message: bytes

    buffers: dict

    def __init__(self, dto: ConnectClientDTO, save_name: str | None = None):
        """Initializes the ServerConnector.

        Args:
            dto (ConnectClientDTO): Client connection data for the local user.
        """
        super().__init__(dto.version)
        self.external_connections = []
        self.local_user = User(dto.name, dto.password)
        if save_name is None:
            self.save_name = self.local_user.name
        else:
            self.save_name = save_name
        self.current_users = [("localhost", self.local_user)]
        self.users = []
        self.local_send_to_server_message = b""
        self.local_send_to_client_message = b""
        self.buffers = {}

    def start_server(self):
        """Starts the server socket and listens for incoming connections.

        Raises:
            Exception: If the server fails to start.
        """
        loger.status("Server starting on all IPv4 interfaces")
        # loger.status(f"Server starting")
        try:
            self.main_socket = socket(AF_INET, SOCK_STREAM)
            self.main_socket.setsockopt(IPPROTO_TCP, TCP_NODELAY, 1)
            self.main_socket.bind(("0.0.0.0", self.server_port))
            self.main_socket.setblocking(False)
            self.main_socket.listen(5)
            loger.status(f"Server success start")
        except Exception as e:
            loger.error("Server startup error with exception:", e)

    def main(self, tick):
        """Main server loop.

        Args:
            tick (int): The current tick of the server loop.
        """
        if self.main_socket is None:
            return

        if tick % 40 and self.access_external_connections:
            try:
                new_socket, addr = self.main_socket.accept()
                new_socket.setsockopt(IPPROTO_TCP, TCP_NODELAY, 1)
                # loger.log(f'New connect {addr=}, {new_socket=}')
                new_socket.setblocking(False)
                self.external_connections.append(new_socket)
            except BlockingIOError:
                pass

        for connect in self.external_connections:
            try:
                d = self.__receive__(connect)
                # loger.log(f"Raw message in <external_connections>: {d}")
                data = self.decode_message(d, True)
                if data is None:
                    pass
                elif data == self.testing_server_message:
                    dto = ConnectServerDTO(
                        version=self.game_version,
                        name=self.save_name
                    )
                    self.__send_to__(
                        connect,
                        {self.true_server_testing: ConnectServerMapper.dto_to_dict(dto)},
                    )
                elif data == self.get_server_assets:
                    self.__send_to__(
                        connect,
                        {self.server_assets: list(Loader.get_load_data().keys())},
                    )
                elif data == self.drop_connect:
                    self.__drop_connect__(connect)
                    loger.log(f"drop connect")
                else:
                    join_data = data.get(self.join_in_game_message)
                    if join_data is not None:
                        dto = ConnectClientMapper.dict_to_dto(join_data)
                        if dto.version:
                            user = self.__find_user__(dto.name)
                            if user is None:
                                user = self.__crate_user__(dto, connect)
                                correct = True
                            else:
                                correct = user.test_password(dto.password)

                            if correct:
                                self.current_users.append((connect, user))
                                self.external_connections.remove(connect)
                                try:
                                    self.connect_player(user.name)
                                except RuntimeError:
                                    self.__send_to__(connect, self.false_join_game)
                                    continue
                                self.__send_to__(connect, self.true_join_game)
                            else:
                                self.__send_to__(connect, self.false_join_game)
                                continue
                    assets_data = data.get(self.request_download_assets)
                    if assets_data is not None:
                        assets = assets_data["absent_assets"]
                        assets_path = [Loader.global_load_data[g] for g in assets]
                        token: str = asyncio.run(
                            CreateToken(
                                assets_path,
                            )
                        )["access_token"]
                        self.__send_to__(
                            connect,
                            {
                                self.data_for_download_assets:
                                    {"counts": len(assets_path), "token": token}
                            }
                        )

            except BlockingIOError:
                pass
            except ConnectionAbortedError:
                pass

        for connect, user in self.current_users:
            try:
                if type(connect) == socket:
                    d = self.__receive__(connect)
                    # loger.log(f"Raw message in <current_users>: {d}")
                else:
                    d = self.local_send_to_server_message
                    self.local_send_to_server_message = b""
                if len(d) == 0:
                    raise BlockingIOError
                data = self.decode_message(d, True)
                if data is None:
                    pass
                elif data == self.drop_connect:
                    self.__drop_connect__(connect)
                    self.disconnect_player(user.name)
                    loger.log(f"drop connect")
                else:
                    try:
                        status_dict = data.get(self.game_status_message)
                        if status_dict is not None:
                            dto = GameDataToServerMapper.dict_to_dto(status_dict)
                            user.add_message(dto)
                    except AttributeError as e:
                        loger.error(f"Game status message {self.game_status_message=}. Data={data} Error: {e}")
            except BlockingIOError as e:
                ...
            except ConnectionAbortedError, ConnectionError, ConnectionResetError:
                self.__drop_connect__(connect)
                self.disconnect_player(user.name)

            for data in user.get_data_from_server:
                game_data = GameDataToClientMapper.dto_to_dict(data)
                try:
                    self.__send_to__(connect, {self.game_status_message: game_data})
                except OSError:
                    ...

    def open_connection(
            self,
            connect_player: Callable[[str], Any],
            disconnect_player: Callable[[str], Any]
    ):
        """Configures the connection callbacks.

        Args:
            connect_player (Callable[[str], Any]): Callback for when a player connects.
            disconnect_player (Callable[[str], Any]): Callback for when a player disconnects.
        """
        self.access_external_connections = True
        self.connect_player = connect_player
        self.disconnect_player = disconnect_player


    def get_user_action(self) -> Generator[tuple[GameDataToServerDTO, str], Any, None]:
        """Generator to iterate over user actions.

        Yields:
            tuple[GameDataToServerDTO, str]: A tuple containing the user action and the user's name.
        """
        for _, user in self.current_users:
            for mes in user.get_user_action:
                yield mes, user.name

    def send_to_user(self, dto: GameDataToClientDTO, user_name: str):
        """Sends data to a specific user.

        Args:
            dto (GameDataToClientDTO): The data to send.
            user_name (str): The name of the user.
        """
        user = self.__find_user__(user_name)
        if user:
            user.send_to_user(dto)

    def get_data_from_server(self) -> Generator[GameDataToClientDTO, Any, None]:
        """Generator to get data received from the server.

        Yields:
            GameDataToClientDTO: The next piece of data from the server.
        """
        if len(self.local_send_to_client_message):
            raw_server_message = self.decode_message(self.local_send_to_client_message)
            self.local_send_to_client_message = b""
            server_answer = raw_server_message.get(self.game_status_message)
            if server_answer is not None:
                yield GameDataToClientMapper.dict_to_dto(server_answer)

    def send_game_data(self, dto: GameDataToServerDTO):
        """Sends game data to the local server.

        Args:
            dto (GameDataToServerDTO): The game data to send.
        """
        self.__local_to_server_send__({
            self.game_status_message: GameDataToServerMapper.dto_to_dict(dto)
        })

    def close(self):
        """Closes all connections.

        Calls the parent class close method.
        """
        for connect in self.external_connections:
            self.__send_to__(connect, self.server_close)
        for connect, _ in self.current_users:
            if connect == "localhost":
                continue
            self.__send_to__(connect, self.server_close)

        super().close()

    def __send_to__(self, connect: socket | str, message: str | dict):
        """Sends a message to a specific connection.

        Args:
            connect (socket | str): The connection (socket or user name string).
            message (str | dict): The message to send.
        """
        if type(message) == dict:
            message = json.dumps(message)
        message = f"<{message}>".encode()
        if type(connect) == str:
            self.local_send_to_client_message = message
        else:
            header = struct.pack(">I", len(message))
            connect.sendall(header + message)

    def __local_to_server_send__(self, message: str | dict):
        """Prepares a message to be sent from local to the server.

        Args:
            message (str | dict): The message to send.
        """
        if type(message) == dict:
            message = json.dumps(message)
        self.local_send_to_server_message = f"<{message}>".encode()

    def __crate_user__(self, dto: ConnectClientDTO, connect: socket) -> User:
        """Creates a new User instance.

        Args:
            dto (ConnectClientDTO): Connection data for the user.
            connect (socket): The socket connection for the user.

        Returns:
            User: The newly created User object.
        """
        user = User(dto.name, dto.password)
        user.connect = connect
        self.users.append(user)
        return user

    def __find_user__(self, name: str) -> User | None:
        """Finds a user by name.

        Args:
            name (str): The name of the user.

        Returns:
            User | None: The User object if found, otherwise None.
        """
        if name == self.local_user.name:
            return self.local_user
        for user in self.users:
            if user.name == name:
                return user
        return None

    def __drop_connect__(self, connect: socket):
        """Closes a connection and removes it from the tracking lists.

        Args:
            connect (socket): The connection to drop.
        """
        if connect in self.external_connections:
            self.external_connections.remove(connect)
        else:
            for pair in self.current_users:
                if pair[0] == connect:
                    self.current_users.remove(pair)
                    break
        connect.close()
