# Relational Database Examples

[![CI](https://github.com/StructuredCS/relational-database-examples/actions/workflows/ci.yml/badge.svg)](https://github.com/StructuredCS/relational-database-examples/actions/workflows/ci.yml)

Code for the [StructuredCS](https://www.youtube.com/@StructuredCS) videos on databases, part of the playlist
"Relational Database Design Full Course". Each folder goes with one video and stands on its own: watch the video,
then run the code. Every number and every psql screen in a video comes from these files.

| Video | The point in one line | Code |
|---|---|---|
| ▶ [B+ Tree Insertion and Deletion, Step by Step](https://youtu.be/rBdDNG6ExL4) | Too full? Split. Too empty? Borrow or merge. A B+ tree grows and shrinks only at the root. | [`b-plus-tree-insertion-deletion/`](b-plus-tree-insertion-deletion) |

New videos are added here as they come out, one every Sunday.

## Run the code

The SQL runs on **PostgreSQL 19**. The easiest way to get it is Docker; the official `postgres:19` image includes
psql and the extensions these examples use (such as `pageinspect`).

```bash
docker run -d --name pg19 -e POSTGRES_PASSWORD=postgres postgres:19
docker cp b-plus-tree-insertion-deletion pg19:/examples          # copy one video's folder in
docker exec -it pg19 psql -U postgres -a -f /examples/postgres-index-pages.sql
```

`-a` prints each statement before its result, so the output reads like the terminal in the video. Each folder's
README lists its files in the order the video uses them. When you're done: `docker rm -f pg19`.

Python examples need Python 3.9 or later and nothing else (standard library only):

```bash
cd b-plus-tree-insertion-deletion
python3 bplustree.py --order 4 insert 10 20 30 40 delete 20   # prints every split, borrow and merge
python3 -m unittest -v
```

Your times and internal IDs (transaction IDs, page numbers) may differ from the video's; the results won't.
CI runs every example on PostgreSQL 19 on every push.

## More

- The rest of the course: [StructuredCS/grokking-relational-database-design](https://github.com/StructuredCS/grokking-relational-database-design)
  (the companion repo for the lessons in the playlist).
- By [Qiang Hao](https://qhao.info/), author of [*Grokking Relational Database Design*](https://mng.bz/PRER).

Licensed under the [MIT License](LICENSE).
