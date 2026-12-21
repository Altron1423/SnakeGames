from libs.snake_ai.train_model import main

RECORDINGS = [
    "session_20261221_024220.jsonl",
]
MODEL_NAME = "tree_v0_test"
TRAINER = "tree"


if __name__ == "__main__":
    main(RECORDINGS, MODEL_NAME, TRAINER)