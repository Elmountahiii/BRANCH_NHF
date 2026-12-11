"""Create or replace an account: python -m tools.add_user <name or email> <role>  (asks for the password)."""
import getpass
import sys

from sqlmodel import Session

from api.auth import ROLES, set_password
from vericlaim.db import UserRow, get_engine


def main(args: list[str]) -> None:
    if len(args) != 2 or args[1] not in ROLES or "|" in args[0]:
        sys.exit(f"usage: python -m tools.add_user <name or email> <{'|'.join(ROLES)}>")
    name = args[0].lower() if "@" in args[0] else args[0]
    password = getpass.getpass("Password (8 characters or more): ")
    if len(password) < 8 or password != getpass.getpass("Repeat: "):
        sys.exit("too short, or the two passwords differ")
    with Session(get_engine()) as db:
        account = db.get(UserRow, name) or UserRow(name=name, role=args[1], salt="", password_hash="")
        account.role, account.verified = args[1], True
        account.email = name if "@" in name else None
        set_password(account, password)
        db.add(account)
        db.commit()
    print(f"saved {name} ({args[1]})")


if __name__ == "__main__":
    main(sys.argv[1:])
