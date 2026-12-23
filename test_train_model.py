
RECORDINGS = [
    "session_20261221_024220.jsonl",
    "session_20261223_040829.jsonl",
]
MODEL_NAME = "tree_himera"
TRAINER = "tree"


if __name__ == "__main__":
    from libs.snake_ai.train_model import main
    main(RECORDINGS, MODEL_NAME, TRAINER)
