
def alpha_beta(node, alpha, beta, maximizing, name):
    # Leaf node
    if isinstance(node, int):
        print("Visited leaf:", node)
        return node, [str(node)]

    best_path = []

    if maximizing:
        value = float("-inf")

        for i, child in enumerate(node):
            child_name = chr(2 * ord(name) - ord("A") + 1 + i)

            score, path = alpha_beta(
                child, alpha, beta, False, child_name
            )

            if score > value:
                value = score
                best_path = path

            alpha = max(alpha, value)

            if alpha >= beta:
                if i + 1 < len(node):
                    print("Pruned at", name, ":", node[i+1:])
                break

    else:
        value = float("inf")

        for i, child in enumerate(node):
            child_name = chr(2 * ord(name) - ord("A") + 1 + i)

            score, path = alpha_beta(
                child, alpha, beta, True, child_name
            )

            if score < value:
                value = score
                best_path = path

            beta = min(beta, value)

            if alpha >= beta:
                if i + 1 < len(node):
                    print("Pruned at", name, ":", node[i+1:])
                break

    return value, [name] + best_path


# Input game tree
tree = [
    [[10, 9], [14, 18]],
    [[5, 4], [50, 3]]
]

value, path = alpha_beta(
    tree,
    float("-inf"),
    float("inf"),
    True,
    "A"
)

print("\nRoot value:", value)
print("Best path:", " -> ".join(path))
