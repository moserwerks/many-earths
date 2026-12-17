# Security

Many Earths is a game and an AI experiment. Its keys and secrets are game logic: they keep a
game fair and checkable, they are not a security product.

Real credentials are a different matter:
- Never put an API key, token, private hostname or address in this repository, in a game
  manifest or in a log. Read keys from environment variables only.
- If you find a real credential here, open an issue that says where, without pasting it, and
  rotate it.
- Game folders submitted by others are untrusted input. Replay them without secrets and
  without network access.
