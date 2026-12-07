def num2words_indian(num):
    # Convert number to Indian currency word format
    try:
        num = int(float(num))
    except (ValueError, TypeError):
        return ""
        
    if num == 0:
        return "Zero"
        
    units = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
             "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen"]
    tens = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
    
    def helper(n):
        if n < 20:
            return units[n]
        elif n < 100:
            return tens[n // 10] + (" " + units[n % 10] if n % 10 != 0 else "")
        elif n < 1000:
            return units[n // 100] + " Hundred" + (" and " + helper(n % 100) if n % 100 != 0 else "")
        return ""

    words = []
    
    # Crores (10,00,00,000)
    if num >= 10000000:
        crores = num // 10000000
        words.append(helper(crores) + " Crore")
        num %= 10000000
        
    # Lakhs (1,00,000)
    if num >= 100000:
        lakhs = num // 100000
        words.append(helper(lakhs) + " Lakh")
        num %= 100000
        
    # Thousands (1,000)
    if num >= 1000:
        thousands = num // 1000
        words.append(helper(thousands) + " Thousand")
        num %= 1000
        
    # Hundreds/Tens/Units
    if num > 0:
        if len(words) > 0:
            words.append("and " + helper(num))
        else:
            words.append(helper(num))
            
    return " ".join(words)

def format_indian_currency(amount):
    # Format amount with Indian comma system (e.g. 2,42,400.00)
    try:
        amount_float = float(amount)
        # Separate integer and decimal parts
        s = f"{amount_float:.2f}"
        int_part, dec_part = s.split('.')
        
        # Reverse the integer part to format from right to left
        reversed_int = int_part[::-1]
        
        chunks = []
        # First group is 3 digits
        chunks.append(reversed_int[:3])
        # Subsequent groups are 2 digits
        remaining = reversed_int[3:]
        for i in range(0, len(remaining), 2):
            chunks.append(remaining[i:i+2])
            
        # Rejoin and reverse back
        formatted_int = ",".join(chunks)[::-1]
        return f"{formatted_int}.{dec_part}"
    except (ValueError, TypeError):
        return str(amount)


# ---------------------------------------------------------------------------
# Pure-Python ISO/IEC 18004 QR Code Generator (Byte mode, EC Level M, V1-V6)
# ---------------------------------------------------------------------------
_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]

# (version, total_data_codewords, ec_per_block, num_blocks_g1, data_per_g1, num_blocks_g2, data_per_g2, alignment_centers)
_QR_SPECS_M = [
    (1, 16, 10, 1, 16, 0, 0, []),
    (2, 28, 16, 1, 28, 0, 0, [6, 18]),
    (3, 44, 26, 1, 44, 0, 0, [6, 22]),
    (4, 64, 18, 2, 32, 0, 0, [6, 26]),
    (5, 86, 24, 2, 43, 0, 0, [6, 30]),
    (6, 108, 16, 4, 27, 0, 0, [6, 34]),
]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator_poly(ec_len):
    g = [1]
    for i in range(ec_len):
        nxt = [0] * (len(g) + 1)
        root = _GF_EXP[i]
        for j, coef in enumerate(g):
            nxt[j] ^= coef
            nxt[j + 1] ^= _gf_mul(coef, root)
        g = nxt
    return g


def _rs_encode(data_cw, ec_len):
    gen = _rs_generator_poly(ec_len)
    res = list(data_cw) + [0] * ec_len
    for i in range(len(data_cw)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data_cw):]


def _encode_qr_bits(payload_bytes):
    # Pick smallest version V1..V6 (Level M, Byte mode)
    chosen = None
    for spec in _QR_SPECS_M:
        # 4 bits mode + 8 bits length + payload + 4 bits terminator
        if len(payload_bytes) <= spec[1] - 2:
            chosen = spec
            break
    if chosen is None:
        raise ValueError("QR payload exceeds V6 Level M capacity (106 bytes).")

    version, total_data_cw, ec_per_blk, n_b1, d_b1, _, _, align = chosen
    bits = []

    def push(val, width):
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    push(0b0100, 4)  # Byte mode
    push(len(payload_bytes), 8)
    for b in payload_bytes:
        push(b, 8)
    max_bits = total_data_cw * 8
    term = min(4, max_bits - len(bits))
    push(0, term)
    while len(bits) % 8 != 0:
        bits.append(0)
    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(bits) < max_bits:
        push(pad_bytes[idx % 2], 8)
        idx += 1

    data_cw = [sum(bits[i + k] << (7 - k) for k in range(8)) for i in range(0, len(bits), 8)]

    blocks = []
    ec_blocks = []
    offset = 0
    for _ in range(n_b1):
        blk = data_cw[offset:offset + d_b1]
        offset += d_b1
        blocks.append(blk)
        ec_blocks.append(_rs_encode(blk, ec_per_blk))

    interleaved = []
    for i in range(d_b1):
        for blk in blocks:
            interleaved.append(blk[i])
    for i in range(ec_per_blk):
        for ec in ec_blocks:
            interleaved.append(ec[i])

    out_bits = []
    for cw in interleaved:
        for shift in range(7, -1, -1):
            out_bits.append((cw >> shift) & 1)
    return version, align, out_bits


def _build_qr_matrix(text):
    payload = text.encode('utf-8')
    version, align, data_bits = _encode_qr_bits(payload)
    size = version * 4 + 17
    modules = [[None] * size for _ in range(size)]
    reserved = [[False] * size for _ in range(size)]

    def set_mod(r, c, val, is_res=True):
        if 0 <= r < size and 0 <= c < size:
            modules[r][c] = bool(val)
            if is_res:
                reserved[r][c] = True

    def place_finder(r0, c0):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = (0 <= dr <= 6 and 0 <= dc <= 6)
                    val = in_outer and (
                        dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4)
                    )
                    set_mod(r, c, val)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment patterns
    for ar in align:
        for ac in align:
            if (ar < 9 and ac < 9) or (ar < 9 and ac > size - 9) or (ar > size - 9 and ac < 9):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)
                    set_mod(ar + dr, ac + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        val = (i % 2 == 0)
        if not reserved[6][i]:
            set_mod(6, i, val)
        if not reserved[i][6]:
            set_mod(i, 6, val)

    # Dark module & format info reservations
    set_mod(4 * version + 9, 8, True)
    for i in range(9):
        if not reserved[8][i]:
            reserved[8][i] = True
        if not reserved[i][8]:
            reserved[i][8] = True
    for i in range(size - 8, size):
        reserved[8][i] = True
        reserved[i][8] = True

    # Place data bits in zig-zag
    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not reserved[r][c]:
                    val = bool(data_bits[bit_idx]) if bit_idx < len(data_bits) else False
                    modules[r][c] = val
                    bit_idx += 1
        col -= 2
        upward = not upward

    # Format info for EC Level M (00) + mask 0..7, BCH(15,5) ^ 0x5412
    def format_bits(mask_id):
        data = (0b00 << 3) | mask_id
        rem = data << 10
        gen = 0b10100110111
        for shift in range(14, 9, -1):
            if rem & (1 << shift):
                rem ^= gen << (shift - 10)
        return ((data << 10) | rem) ^ 0x5412

    def mask_fn(mask_id, r, c):
        if mask_id == 0:
            return (r + c) % 2 == 0
        if mask_id == 1:
            return r % 2 == 0
        if mask_id == 2:
            return c % 3 == 0
        if mask_id == 3:
            return (r + c) % 3 == 0
        if mask_id == 4:
            return ((r // 2) + (c // 3)) % 2 == 0
        if mask_id == 5:
            return ((r * c) % 2 + (r * c) % 3) == 0
        if mask_id == 6:
            return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
        return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0

    best_score = None
    best_grid = None
    for m_id in range(8):
        grid = [row[:] for row in modules]
        for r in range(size):
            for c in range(size):
                if not reserved[r][c] and mask_fn(m_id, r, c):
                    grid[r][c] = not grid[r][c]

        fmt = format_bits(m_id)
        f_bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]
        coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
        coords2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8),
                   (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
        for idx, (fr, fc) in enumerate(coords1):
            grid[fr][fc] = bool(f_bits[idx])
        for idx, (fr, fc) in enumerate(coords2):
            grid[fr][fc] = bool(f_bits[idx])

        # Penalty rule 1 + 2 + 4 (fast & effective)
        score = 0
        for r in range(size):
            run = 1
            for c in range(1, size):
                if grid[r][c] == grid[r][c - 1]:
                    run += 1
                    if run == 5:
                        score += 3
                    elif run > 5:
                        score += 1
                else:
                    run = 1
        for c in range(size):
            run = 1
            for r in range(1, size):
                if grid[r][c] == grid[r - 1][c]:
                    run += 1
                    if run == 5:
                        score += 3
                    elif run > 5:
                        score += 1
                else:
                    run = 1
        for r in range(size - 1):
            for c in range(size - 1):
                if grid[r][c] == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1]:
                    score += 3
        dark = sum(1 for row in grid for val in row if val)
        pct = abs((dark * 100) // (size * size) - 50) // 5
        score += pct * 10

        if best_score is None or score < best_score:
            best_score = score
            best_grid = grid

    return best_grid


def generate_qr_data_uri(text, scale=6, border=4):
    """Return a crisp base64-encoded PNG data URI for a QR code encoding `text`."""
    import base64
    from io import BytesIO
    from PIL import Image

    grid = _build_qr_matrix(text)
    size = len(grid)
    img_px = (size + border * 2) * scale
    img = Image.new("RGB", (img_px, img_px), "white")
    pixels = img.load()
    for r, row in enumerate(grid):
        for c, is_dark in enumerate(row):
            if is_dark:
                y0 = (r + border) * scale
                x0 = (c + border) * scale
                for dy in range(scale):
                    for dx in range(scale):
                        pixels[x0 + dx, y0 + dy] = (17, 24, 39)
    buf = BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"
