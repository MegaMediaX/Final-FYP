"""Manage people and device keys of a hosted server. Run it on the server, next to the data folder.

  python3 admin.py --data DIR add-user NAME          (asks for the password; also changes it)
  python3 admin.py --data DIR delete-user NAME
  python3 admin.py --data DIR add-device ID board|camera   (prints the key once)
  python3 admin.py --data DIR revoke-device ID
  python3 admin.py --data DIR list
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

from accounts import Accounts


def run(accounts: Accounts, args) -> str:
    if args.action == "add-user":
        first = getpass.getpass("Password: ")
        if getpass.getpass("Again: ") != first:
            raise ValueError("the two passwords differ")
        accounts.set_user(args.name, first)
        return f"user {args.name} saved; their old sessions are closed"
    if args.action == "delete-user":
        if not accounts.delete_user(args.name):
            raise ValueError("no such user")
        return "deleted"
    if args.action == "add-device":
        key = accounts.add_device(args.id, args.kind)
        return f"device {args.id} ({args.kind}) key, shown only now:\n{key}"
    if args.action == "revoke-device":
        if not accounts.revoke_device(args.id):
            raise ValueError("no such active device")
        return "revoked"
    devices = [f"  {d['id']}  {d['kind']}{'  REVOKED' if d['revoked'] else ''}" for d in accounts.devices()]
    return "\n".join(["users: " + ", ".join(accounts.users()), "devices:", *devices])


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", default=os.environ.get("FYP_DATA", str(Path(__file__).parent.parent / "data")))
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("add-user", "delete-user"):
        actions.add_parser(name).add_argument("name")
    device = actions.add_parser("add-device")
    device.add_argument("id")
    device.add_argument("kind", choices=["board", "camera"])
    actions.add_parser("revoke-device").add_argument("id")
    actions.add_parser("list")
    args = parser.parse_args(argv)
    os.umask(0o077)
    Path(args.data).mkdir(parents=True, exist_ok=True)
    accounts = Accounts(str(Path(args.data) / "accounts.sqlite3"))
    try:
        print(run(accounts, args))
        return 0
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        accounts.close()


if __name__ == "__main__":
    sys.exit(main())
