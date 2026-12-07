"""Astral Age Sprint - entry program (make.fun program/v1 harness).

Copies the pre-rendered 8-still sheet (keyframes.jpg, made from video.mp4
with the exact commands in the competition brief) to /output/entry.png
and prints that path. Python 3.13, standard library only.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    src = os.path.join(HERE, "keyframes.jpg")
    shutil.copyfile(src, out)
    # Sanity check: the gate takes at most 1,048,576 bytes.
    size = os.path.getsize(out)
    assert 0 < size <= 1048576, "entry.png is %d bytes" % size
    print(out)


if __name__ == "__main__":
    main()
