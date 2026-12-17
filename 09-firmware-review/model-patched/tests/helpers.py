def feed(board, text: str) -> None:
    board.fw.serial_write(text.encode("latin-1"))
