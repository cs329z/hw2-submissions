import os


def hit(name):
    if os.environ.get("CAIRN_CRASH_AT") == name:
        os._exit(86)
