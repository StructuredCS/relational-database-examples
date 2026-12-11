# B+ Tree Insertion and Deletion, Step by Step

[![Watch: B+ Tree Insertion and Deletion, Step by Step](https://img.youtube.com/vi/VIDEO_ID/maxresdefault.jpg)](https://youtu.be/VIDEO_ID)

▶ **[Watch the video on YouTube](https://youtu.be/VIDEO_ID)** (12 minutes)

Most database indexes are B+ trees. A B+ tree stays balanced because it only changes shape in two ways:
a node that gets too full **splits**, and a node that gets too empty **borrows** a key from a sibling or **merges** with one.
Splits can climb all the way up and add a new root; merges can climb up and remove it.
So a B+ tree grows and shrinks only at the root, and every leaf stays on the same level.

## The rule of thumb

Order *n* = the most children a node can have. At order 4 a node holds at most 3 keys, a leaf keeps at least 2,
and an inner node keeps at least 2 children.

| | Leaf | Inner node |
|---|---|---|
| **Insert: too full** | Split; the right leaf's first key is **copied** up | Split; the middle key **moves** up (it stays in neither half) |
| **Delete: too empty** | Borrow from a sibling that can spare a key (left first); otherwise merge with it (left first) and remove the separator above | Same: borrow through the parent, or merge and pull the separator down |
| **The root** | Splits → the tree grows one level | Left with one child → that child becomes the root and the tree shrinks one level |

A key deleted from a leaf may stay above as a separator: it still routes searches correctly.

## The code, step by step

Running example: the keys are order numbers, the `order_id` of an `orders` table, so the hand-traced tree and the
PostgreSQL index are the same idea. Each step links to its place in the video.

| Step | In the video | File | Run |
|---|---|---|---|
| 1. What a B+ tree is for: a table, its index, three nodes to find one order | [0:00](https://youtu.be/VIDEO_ID?t=0) | — | — |
| 2. Insertion, a tiny example: fill a leaf, split it, copy the key up | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `bplustree.py` | `python3 bplustree.py --order 4 insert 20 50 80 35 65` |
| 3. Deletion, a tiny example: borrow, then merge and shrink | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `bplustree.py` | `python3 bplustree.py --order 4 insert 20 50 80 35 65 delete 20 35` |
| 4. Full example, insertion: 11 orders, three leaf splits, an inner split (insert 75) | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `bplustree.py` | `python3 bplustree.py --order 4 insert 20 50 80 35 65 10 90 25 15 70 75` |
| 5. Full example, deletion: borrow (35), merge (65), stale separator (20), merge cascade and a shorter tree (15) | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `bplustree.py` | `python3 bplustree.py --order 4 insert 20 50 80 35 65 10 90 25 15 70 75 delete 35 65 20 15` |
| 6. Check your own answers with the script | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `bplustree.py`, `test_bplustree.py` | `python3 -m unittest -v` |
| 7. A real B+ tree: PostgreSQL 19's index on 100,000 orders, before and after a big DELETE | [m:ss](https://youtu.be/VIDEO_ID?t=SECONDS) | `postgres-index-pages.sql` | see below |

### Check your homework

`bplustree.py` needs Python 3.9 or later and nothing else. Give it an order, then `insert` or `delete` followed by keys;
it prints what happened at every step (each split, borrow and merge) and the tree after it, and checks every rule as it goes:

```bash
python3 bplustree.py --order 5 insert 8 3 12 1 7 delete 3
```

`test_bplustree.py` runs 3,000 random inserts and deletes for orders 3 to 8 and compares the tree with a sorted set,
plus the order-4 rules from the video.

### Run the PostgreSQL part

```bash
docker run -d --name pg19 -e POSTGRES_PASSWORD=postgres postgres:19
docker cp postgres-index-pages.sql pg19:/tmp/
docker exec -it pg19 psql -U postgres -a -f /tmp/postgres-index-pages.sql
```

It needs a superuser because `pageinspect` reads raw index pages. You should see a two-level tree (`level` 1):
a root with 274 children and leaves of 367 items (366 order numbers plus the page's high key), each linked to the next.
After `DELETE … BETWEEN 2 AND 733` and `VACUUM (INDEX_CLEANUP ON)`, the emptied leaf is deleted (type `d`),
but leaf 1, left with a single key, is **not** merged with a neighbour.

## Notes

- **Books differ on the inner split.** This script (and the video) follows the USFCA B+ tree visualizer: at order 4 the
  left half keeps two keys and the third moves up. Silberschatz et al. (*Database System Concepts*) keep one and move the
  second up. Only the insert-75 step depends on it. The USFCA visualizer also lets a leaf drop to one key, so its
  deletions differ from the video's; use this script to check answers.
- **Rules used** (Silberschatz et al., ch. 14): a leaf holds between ⌈(n−1)/2⌉ and n−1 keys; an inner node other than
  the root has between ⌈n/2⌉ and n children; borrow first, merge when a sibling can't spare a key.
- **PostgreSQL doesn't merge half-empty pages.** Its nbtree README: "We consider deleting an entire page from the btree
  only when it's become completely empty of items." Plain `VACUUM` may skip index cleanup on a small table, which is why
  the script asks for `INDEX_CLEANUP ON`.

## Next

**Transaction Isolation Levels in PostgreSQL**: which level stops which bug (coming next).
