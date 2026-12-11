"""A small B+ tree that prints every step, so you can check B+ tree insertion and deletion by hand.

    python3 bplustree.py --order 4 insert 10 20 30 40 delete 20

Rules (order n = the most children a node may have; Silberschatz et al., Database System Concepts):
  * every node holds at most n - 1 keys
  * a leaf other than the root holds at least ceil((n - 1) / 2) keys
  * an inner node other than the root has at least ceil(n / 2) children
  * all leaves are on the same level, and each leaf points to the next one

Insertion: a full leaf splits, keeping ceil(n / 2) keys on the left; the right leaf's first key is COPIED up.
           A full inner node splits around its middle key, which MOVES up (it stays in neither half).
Deletion:  a leaf that drops below the minimum first borrows from a sibling (left sibling first);
           if neither sibling can spare a key, it merges with one (left sibling first).
           A key deleted from a leaf may stay above as a separator: it still routes searches correctly.
"""
import argparse
from math import ceil


class Node:
    def __init__(self, keys=None, children=None):
        self.keys = keys or []
        self.children = children      # None for a leaf
        self.next = None              # leaves only: the leaf to the right

    @property
    def leaf(self):
        return self.children is None

    def __str__(self):
        return "[" + " ".join(str(k) for k in self.keys) + "]"


class BPlusTree:
    def __init__(self, order=4):
        if order < 3:
            raise ValueError("order must be at least 3")
        self.order = order
        self.max_keys = order - 1
        self.min_leaf_keys = ceil((order - 1) / 2)
        self.min_inner_keys = ceil(order / 2) - 1
        self.root = Node()
        self.log = []                 # what happened during the last insert or delete

    # ---------------------------------------------------------------- search
    def _path_to_leaf(self, key):
        """Root-to-leaf path as (node, index of the child we went down to)."""
        node, path = self.root, []
        while not node.leaf:
            i = 0
            while i < len(node.keys) and key >= node.keys[i]:
                i += 1
            path.append((node, i))
            node = node.children[i]
        return node, path

    def __contains__(self, key):
        leaf, _ = self._path_to_leaf(key)
        return key in leaf.keys

    # ---------------------------------------------------------------- insertion
    def insert(self, key):
        self.log = []
        leaf, path = self._path_to_leaf(key)
        if key in leaf.keys:
            self.log.append(f"{key} is already in leaf {leaf}; nothing to do")
            return
        leaf.keys.append(key)
        leaf.keys.sort()
        if len(leaf.keys) <= self.max_keys:
            self.log.append(f"insert {key}: leaf is now {leaf}")
            return
        full = str(leaf)
        keep = ceil(self.order / 2)
        right = Node(leaf.keys[keep:])
        leaf.keys = leaf.keys[:keep]
        right.next, leaf.next = leaf.next, right
        self.log.append(f"insert {key}: leaf {full} is too full; split into {leaf} {right}, "
                        f"copy {right.keys[0]} up")
        self._insert_in_parent(leaf, right.keys[0], right, path)

    def _insert_in_parent(self, left, key, right, path):
        if not path:
            self.root = Node([key], [left, right])
            self.log.append(f"new root {self.root}: the tree grows one level, to height {self.height()}")
            return
        parent, i = path.pop()
        parent.keys.insert(i, key)
        parent.children.insert(i + 1, right)
        if len(parent.keys) <= self.max_keys:
            self.log.append(f"inner node is now {parent}")
            return
        full = str(parent)
        keep = ceil((self.order + 1) / 2)          # children that stay on the left
        up = parent.keys[keep - 1]
        new = Node(parent.keys[keep:], parent.children[keep:])
        parent.keys, parent.children = parent.keys[:keep - 1], parent.children[:keep]
        self.log.append(f"inner node {full} is too full; split into {parent} {new}, move {up} up")
        self._insert_in_parent(parent, up, new, path)

    # ---------------------------------------------------------------- deletion
    def delete(self, key):
        self.log = []
        leaf, path = self._path_to_leaf(key)
        if key not in leaf.keys:
            self.log.append(f"{key} is not in the tree; nothing to do")
            return
        leaf.keys.remove(key)
        self.log.append(f"delete {key}: leaf is now {leaf}")
        if any(key in node.keys for node, _ in path):
            self.log.append(f"{key} stays above as a separator; searches still go the right way")
        if path and len(leaf.keys) < self.min_leaf_keys:
            self._fix_underflow(leaf, path)

    def _fix_underflow(self, node, path):
        parent, i = path.pop()
        kind = "leaf" if node.leaf else "inner node"
        need = self.min_leaf_keys if node.leaf else self.min_inner_keys
        left = parent.children[i - 1] if i > 0 else None
        right = parent.children[i + 1] if i + 1 < len(parent.children) else None
        state = f"{kind} {node} has" if node.keys else f"{kind} is empty:"
        self.log.append(f"{state} too few keys (minimum {need})")

        if left and len(left.keys) > need:                       # borrow from the left sibling
            if node.leaf:
                node.keys.insert(0, left.keys.pop())
                parent.keys[i - 1] = node.keys[0]
            else:
                node.keys.insert(0, parent.keys[i - 1])
                parent.keys[i - 1] = left.keys.pop()
                node.children.insert(0, left.children.pop())
            self.log.append(f"borrow from left sibling: {left} {node}, parent is now {parent}")
            return
        if right and len(right.keys) > need:                     # borrow from the right sibling
            if node.leaf:
                node.keys.append(right.keys.pop(0))
                parent.keys[i] = right.keys[0]
            else:
                node.keys.append(parent.keys[i])
                parent.keys[i] = right.keys.pop(0)
                node.children.append(right.children.pop(0))
            self.log.append(f"borrow from right sibling: {node} {right}, parent is now {parent}")
            return

        if left:                                                 # merge, left sibling first
            a, b, j = left, node, i - 1
        else:
            a, b, j = node, right, i
        sep = parent.keys.pop(j)
        parent.children.pop(j + 1)
        if a.leaf:
            a.keys += b.keys
            a.next = b.next
            self.log.append(f"merge leaves into {a}; remove separator {sep} from the parent")
        else:
            a.keys += [sep] + b.keys
            a.children += b.children
            self.log.append(f"merge inner nodes into {a}, pulling separator {sep} down")

        if parent is self.root:
            if not parent.keys:
                self.root = a
                self.log.append(f"the root is empty; {a} becomes the root and the tree shrinks "
                                f"to height {self.height()}")
            else:
                self.log.append(f"root is now {parent}")
        elif len(parent.keys) < self.min_inner_keys:
            self._fix_underflow(parent, path)
        else:
            self.log.append(f"parent is now {parent}")

    # ---------------------------------------------------------------- looking at the tree
    def levels(self):
        level, out = [self.root], []
        while level:
            out.append(level)
            level = [c for n in level if not n.leaf for c in n.children]
        return out

    def height(self):
        return len(self.levels())

    def keys(self):
        """All keys, read left to right along the leaf chain."""
        node = self.root
        while not node.leaf:
            node = node.children[0]
        out = []
        while node:
            out += node.keys
            node = node.next
        return out

    def __str__(self):
        return "\n".join(" ".join(str(n) for n in level) for level in self.levels())

    def show(self):
        """The tree indented, one node per line, each child labelled with the keys it covers:

            [50]
              below 50  -> [20 35]
              50 and up -> [50 80]
        """
        def span(lo, hi):
            if lo is None:
                return f"below {hi}"
            if hi is None:
                return f"{lo} and up"
            if isinstance(lo, int) and isinstance(hi, int):
                return f"{lo} to {hi - 1}"
            return f"{lo} up to {hi}"

        lines = [str(self.root)]

        def walk(node, lo, hi, depth):
            bounds = [lo] + node.keys + [hi]
            labels = [span(bounds[c], bounds[c + 1]) for c in range(len(node.children))]
            width = max(len(t) for t in labels)
            for label, child, c in zip(labels, node.children, range(len(labels))):
                lines.append("    " * depth + "  " + label.ljust(width) + " -> " + str(child))
                if not child.leaf:
                    walk(child, bounds[c], bounds[c + 1], depth + 1)

        if not self.root.leaf:
            walk(self.root, None, None, 0)
        return "\n".join(lines)

    def check(self):
        """Raise AssertionError if any B+ tree rule is broken."""
        leaf_depths = set()

        def walk(node, lo, hi, depth):
            assert node.keys == sorted(node.keys), f"{node} is not sorted"
            assert len(node.keys) <= self.max_keys, f"{node} has too many keys"
            for k in node.keys:
                assert (lo is None or k >= lo) and (hi is None or k < hi), f"{k} in {node} is out of range"
            if node.leaf:
                leaf_depths.add(depth)
                if node is not self.root:
                    assert len(node.keys) >= self.min_leaf_keys, f"leaf {node} has too few keys"
                return
            assert len(node.children) == len(node.keys) + 1, f"{node} has the wrong number of children"
            if node is not self.root:
                assert len(node.keys) >= self.min_inner_keys, f"inner node {node} has too few keys"
            else:
                assert node.keys, "an inner root needs at least one key"
            bounds = [lo] + node.keys + [hi]
            for c, child in enumerate(node.children):
                walk(child, bounds[c], bounds[c + 1], depth + 1)

        walk(self.root, None, None, 0)
        assert len(leaf_depths) == 1, "leaves are not all on the same level"
        chain = self.keys()
        assert chain == sorted(chain), "the leaf chain is out of order"


def main():
    p = argparse.ArgumentParser(description="Insert and delete keys in a B+ tree, printing every step.")
    p.add_argument("--order", type=int, default=4, help="most children per node (default 4)")
    p.add_argument("steps", nargs="+", help="'insert' or 'delete', followed by keys, e.g. insert 10 20 delete 10")
    args = p.parse_args()

    tree, action = BPlusTree(args.order), "insert"
    print(f"order {args.order}: at most {tree.max_keys} keys per node, "
          f"leaves keep at least {tree.min_leaf_keys}, inner nodes at least {tree.min_inner_keys + 1} children")
    for word in args.steps:
        if word in ("insert", "delete"):
            action = word
            continue
        key = int(word) if word.lstrip("-").isdigit() else word
        getattr(tree, action)(key)
        tree.check()
        print()
        print(f"== {action} {key}")
        for line in tree.log:
            print("   " + line)
        print(tree.show())


if __name__ == "__main__":
    main()
