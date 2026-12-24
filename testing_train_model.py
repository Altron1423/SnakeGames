RECORDINGS = [
    "session_20261224_062748.jsonl",
]
MODEL_NAME = "tree_left"
TRAINER = "tree"


if __name__ == "__main__":
    from libs.snake_ai.train_model import main
    main(RECORDINGS, MODEL_NAME, TRAINER)
