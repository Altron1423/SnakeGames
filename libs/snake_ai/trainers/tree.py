from sklearn.tree import DecisionTreeClassifier


def build() -> DecisionTreeClassifier:
    return DecisionTreeClassifier(
        max_depth=12,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=0,
    )