

PAGE_SIZE = 1024
PAGE_TABLE = {0: 5, 1: 2, 2: 9, 3: 1}
SEGMENT_TABLE = {0: (1000, 400), 1: (2200, 300), 2: (500, 150)}  # {segment: (base, limit)}


class PageFault(Exception):
    pass


class SegmentationFault(Exception):
    pass


def translate_paged(logical_address):
    page_number = logical_address // PAGE_SIZE
    offset = logical_address % PAGE_SIZE
    if page_number not in PAGE_TABLE:
        raise PageFault(
            f"logical address {logical_address} -> page {page_number} not in PAGE_TABLE"
        )
    frame = PAGE_TABLE[page_number]
    physical_address = frame * PAGE_SIZE + offset
    return physical_address, page_number, offset, frame


def translate_segmented(segment, offset):
    if segment not in SEGMENT_TABLE:
        raise SegmentationFault(f"segment {segment} does not exist in SEGMENT_TABLE")
    base, limit = SEGMENT_TABLE[segment]
    if offset >= limit:
        raise SegmentationFault(
            f"(segment={segment}, offset={offset}): offset {offset} >= limit {limit}"
        )
    return base + offset


def report_paged(address):
    try:
        physical, page, offset, frame = translate_paged(address)
        print(f"Paged  {address:>6} -> page {page}, offset {offset:>4}, "
              f"frame {frame} -> physical address {physical}")
    except PageFault as e:
        print(f"Paged  {address:>6} -> PAGE FAULT ({e})")


def report_segmented(segment, offset):
    try:
        physical = translate_segmented(segment, offset)
        print(f"Seg    (seg={segment}, offset={offset}) -> physical address {physical}")
    except SegmentationFault as e:
        print(f"Seg    (seg={segment}, offset={offset}) -> SEGMENTATION FAULT ({e})")


if __name__ == "__main__":
    print("--- Paged translation (page size 1024) ---")
    for addr in (260, 1500, 3000, 5000):
        report_paged(addr)

    print("\n--- Segmented translation ---")
    for seg, off in ((0, 150), (1, 350), (2, 100)):
        report_segmented(seg, off)