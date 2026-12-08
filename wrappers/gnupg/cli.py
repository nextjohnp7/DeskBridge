"""CLI entry point for the GnuPG wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import decrypt, encrypt, list_keys


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge gnupg")
    sub = parser.add_subparsers(dest="command")

    enc = sub.add_parser("encrypt", help="Encrypt a file for a recipient")
    enc.add_argument("--input", required=True, help="Input file path to encrypt")
    enc.add_argument("--recipient", required=True, help="Recipient key ID or email")
    enc.add_argument("--output", required=True, help="Output encrypted file path")
    enc.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    dec = sub.add_parser("decrypt", help="Decrypt an encrypted file")
    dec.add_argument("--input", required=True, help="Input encrypted file path")
    dec.add_argument("--output", required=True, help="Output decrypted file path")
    dec.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    lk = sub.add_parser("list-keys", help="List available public keys")
    lk.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "encrypt":
        result = encrypt(args.input, args.recipient, args.output)
    elif args.command == "decrypt":
        result = decrypt(args.input, args.output)
    elif args.command == "list-keys":
        result = list_keys()
    else:
        parser.print_help()
        sys.exit(1)

    if result["ok"]:
        print(f"[OK] {result['message']}")
    else:
        print(f"[FAILED] {result['error']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
