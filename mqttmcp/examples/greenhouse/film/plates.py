"""Render the scene artwork from the recording and its source diagram."""

import art
import receipts

if __name__ == "__main__":
    art.make()
    art.archive_plates()
    receipts.plates()
    art.closing_plates()
