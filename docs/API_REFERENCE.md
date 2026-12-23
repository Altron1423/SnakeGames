# Основные API SnakeGames

## Приложение

App находится в SNAIK_START.py и наследуется от Application.

- run() — основной цикл приложения.
- add_functions(...) — регистрирует функции, вызываемые интерфейсом.
- give_function(...) — возвращает зарегистрированную функцию по пути вызова.
- run_more() — выполняет игровой и сетевой циклы, когда запущена игра.

## Игровой сервер

GameServer находится в libs/game/game_server.py.

- set_game_data(save_full, get_user_action, send_to_user, player_name) — связывает сервер с сохранением и сетевым слоем.
- start() — устанавливает активный блок карты.
- main() — обрабатывает действия игроков, обновляет мир и отправляет DTO.
- player_connect(name) / player_disconnect(name) — подключают и отключают игроков.
- summon_new_player(name) — создаёт игрока из конфигурации расы.
- saving() — сохраняет состояние мира.

## Игровой клиент

GameClient находится в libs/game/game_client.py.

- set_game_data(get_data_from_server, send_game_data, window) — настраивает сетевые функции и окно.
- main() — отправляет действия и обрабатывает обновления сервера.
- update_entities(entities, animation_tick) — обновляет клиентские представления сущностей.
- update_player(player_data, position) — обновляет локального игрока.
- moving_to(direction) — изменяет направление движения камеры/ввода.
- draw() — обновляет камеру и добавляет её поверхность в очередь отрисовки.

## Сетевые соединения

ClientConnector в libs/conecting/client.py:
- start_client() — создаёт TCP-сокет.
- connect(address) — подключается к серверу.
- find_servers() — проверяет доступность игрового сервера на локальном адресе.
- join_game() — запрашивает вход в игру.
- send_game_data(dto) — отправляет действия игрока.
- get_data_from_server() — выдаёт полученные обновления.

ServerConnector в libs/conecting/server.py:
- start_server() — запускает TCP-сервер.
- main(tick) — обрабатывает сетевые сообщения.
- get_user_action() — выдаёт действия подключённых игроков.
- send_to_user(dto, user_name) — отправляет обновление конкретному игроку.

## DTO

Основные сетевые структуры:
- ConnectClientDTO и ConnectServerDTO — данные подключения и объявления сервера.
- GameDataToServerDTO — действия клиента.
- GameDataToClientDTO — состояние мира, сущности, состояние игрока, игровой тик и animation_tick.

Определения DTO находятся в libs/dtos/, преобразования — в libs/mappers/.
