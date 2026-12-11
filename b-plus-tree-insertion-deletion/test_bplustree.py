"""python3 -m unittest -v   (from this folder)"""
import random
import unittest

from bplustree import BPlusTree


class RandomOperations(unittest.TestCase):
    def test_matches_a_sorted_set_for_orders_3_to_8(self):
        for order in range(3, 9):
            rng = random.Random(order)
            tree, expected = BPlusTree(order), set()
            for _ in range(3000):
                key = rng.randrange(200)
                if rng.random() < 0.55:
                    tree.insert(key)
                    expected.add(key)
                else:
                    tree.delete(key)
                    expected.discard(key)
                tree.check()
                self.assertEqual(tree.keys(), sorted(expected), f"order {order}")
            for key in list(expected):               # empty it completely
                tree.delete(key)
                tree.check()
            self.assertEqual(tree.keys(), [])
            self.assertEqual(tree.height(), 1)


class OrderFourRules(unittest.TestCase):
    def test_leaf_split_copies_the_right_leafs_first_key_up(self):
        t = BPlusTree(4)
        for k in (10, 20, 30, 40):
            t.insert(k)
        self.assertEqual(str(t), "[30]\n[10 20] [30 40]")

    def test_inner_split_moves_the_middle_key_up(self):
        t = BPlusTree(4)
        for k in (10, 20, 30, 40, 50, 60, 70, 80, 90, 95):
            t.insert(k)
        self.assertEqual(str(t), "[70]\n[30 50] [90]\n[10 20] [30 40] [50 60] [70 80] [90 95]")

    def test_deleted_key_can_stay_as_a_separator(self):
        t = BPlusTree(4)
        for k in (10, 20, 30, 40, 50):
            t.insert(k)
        t.delete(30)
        self.assertEqual(str(t), "[30]\n[10 20] [40 50]")


class Printing(unittest.TestCase):
    def test_show_labels_what_each_child_covers(self):
        t = BPlusTree(4)
        for k in (20, 50, 80, 35, 65, 10, 90, 25, 15, 70, 75):
            t.insert(k)
        self.assertEqual(t.show(), "\n".join([
            "[70]",
            "  below 70  -> [25 50]",
            "      below 25 -> [10 15 20]",
            "      25 to 49 -> [25 35]",
            "      50 to 69 -> [50 65]",
            "  70 and up -> [80]",
            "      70 to 79  -> [70 75]",
            "      80 and up -> [80 90]"]))


if __name__ == "__main__":
    unittest.main()
