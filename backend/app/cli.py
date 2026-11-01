"""python -m app.cli hash        → vraagt een wachtwoord, print de hash voor KN_PASSWORD_HASH
python -m app.cli sleutel     → print een willekeurige KN_SESSION_SECRET"""

import getpass
import secrets
import sys

from .auth import hash_password


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "hash":
        print(hash_password(getpass.getpass("Wachtwoord: ")))
    elif cmd == "sleutel":
        print(secrets.token_urlsafe(48))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
