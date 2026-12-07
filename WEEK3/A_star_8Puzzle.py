# 8-Puzzle using A* Search
# Heuristic 1: Number of misplaced tiles
# Heuristic 2: Manhattan distance

import heapq


def display(state):
    for i in range(0, 9, 3):
        print(state[i], state[i + 1], state[i + 2])
    print()


# h(n) = number of tiles not in their goal position (blank ignored)
def misplaced_tiles(state, goal):
    count = 0
    for i in range(9):
        if state[i] != 0 and state[i] != goal[i]:
            count += 1
    return count


# h(n) = sum of horizontal + vertical distance of every tile from its goal
def manhattan_distance(state, goal):
    distance = 0
    for i in range(9):
        tile = state[i]
        if tile != 0:
            goal_index = goal.index(tile)
            distance += abs(i // 3 - goal_index // 3) + abs(i % 3 - goal_index % 3)
    return distance


def get_neighbors(state):
    neighbors = []
    blank = state.index(0)
    row, col = divmod(blank, 3)

    for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:   # Up, Down, Left, Right
        new_row, new_col = row + dr, col + dc
        if 0 <= new_row < 3 and 0 <= new_col < 3:
            new_pos = new_row * 3 + new_col
            new_state = list(state)
            new_state[blank], new_state[new_pos] = new_state[new_pos], new_state[blank]
            neighbors.append(tuple(new_state))

    return neighbors


def a_star(start, goal, heuristic):
    # Each entry in the open list: (f, g, state, path)
    open_list = [(heuristic(start, goal), 0, start, [start])]
    visited = set()
    nodes_expanded = 0

    while open_list:
        # Pick the node with minimum f(n) = g(n) + h(n)
        f, g, state, path = heapq.heappop(open_list)

        if state in visited:
            continue
        visited.add(state)

        if state == goal:
            return path, g, nodes_expanded

        nodes_expanded += 1

        for child in get_neighbors(state):
            if child not in visited:
                new_g = g + 1
                new_f = new_g + heuristic(child, goal)
                heapq.heappush(open_list, (new_f, new_g, child, path + [child]))

    return None, -1, nodes_expanded


# Main Program
start = tuple(map(int, input("Enter initial state (0 for blank): ").split()))
goal = tuple(map(int, input("Enter goal state (0 for blank): ").split()))

for name, heuristic in [("Misplaced Tiles", misplaced_tiles),
                        ("Manhattan Distance", manhattan_distance)]:

    print("\n========== A* using", name, "==========")
    print("Initial State:")
    display(start)

    path, cost, expanded = a_star(start, goal, heuristic)

    if path is None:
        print("No solution found.")
        continue

    print("Goal State Reached!")
    print("Cost:", cost)
    print("Nodes expanded:", expanded)

    print("\nSolution Path:")
    for step, state in enumerate(path):
        print("Step", step, "| h =", heuristic(state, goal))
        display(state)
