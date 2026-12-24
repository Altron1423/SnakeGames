import SNAIK_START


if __name__ == "__main__":
    game = SNAIK_START.App()
    game.user_data = SNAIK_START.ConnectClientDTO(
        version=SNAIK_START.CORE.version,
        name="JIbICbIM_TT",
        password="128"
    )
    game.run()
