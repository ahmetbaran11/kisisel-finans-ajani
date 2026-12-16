"""PDF'in düşük seviyeli okunması — harici kütüphane YOK (stdlib zlib).

BU MODÜL PROJENİN KONUSU DEĞİLDİR. Nesne sözlükleri, FlateDecode akışları,
sayfa ağacı, font kaynakları ve ToUnicode CMap'leri gibi PDF biçiminin
mekanik ayrıntılarını çözer. Mimari anlatıda yeri yoktur; `pdf_metin.py`
bunu sarar ve yukarıya tek bir `metni_cikar()` sunar.

NEDEN ELDE YAZILDI: projenin kuralı harici bağımlılık kullanmamaktır
(pypdf, pdfplumber yok). Kural, ekstre okuyucuların da aynı kısıtla
yaşamasını gerektirir.

DESTEKLENENLER: FlateDecode, PNG öngörücüleri, Tj/TJ/'/\" metin
operatörleri, Type0 (Identity-H) iki baytlık fontlar, WinAnsiEncoding,
font bazlı ToUnicode eşlemleri. Font bazlı olması ŞARTTIR: bütün
eşlemleri tek sözlükte birleştirmek "TR54 0006" metnini "TR54 ZZZnItZ"
hâline getirir, çünkü aynı kod farklı fontlarda farklı karakterdir.

DESTEKLENMEYENLER: şifreli PDF, nesne akışları (ObjStm), taranmış
görüntü-PDF'ler (metin katmanı yoktur; OCR kapsam dışıdır).
"""
from __future__ import annotations

import re
import zlib

def png_predict(data, colors, bpc, columns):
    bpp = max(1, (colors * bpc + 7) // 8)
    rowlen = (columns * colors * bpc + 7) // 8
    out = bytearray()
    prev = bytearray(rowlen)
    i = 0
    while i < len(data):
        ft = data[i]; i += 1
        row = bytearray(data[i:i + rowlen]); i += rowlen
        if len(row) < rowlen:
            row.extend(b'\x00' * (rowlen - len(row)))
        if ft == 1:
            for j in range(bpp, rowlen): row[j] = (row[j] + row[j - bpp]) & 0xFF
        elif ft == 2:
            for j in range(rowlen): row[j] = (row[j] + prev[j]) & 0xFF
        elif ft == 3:
            for j in range(rowlen):
                left = row[j - bpp] if j >= bpp else 0
                row[j] = (row[j] + ((left + prev[j]) >> 1)) & 0xFF
        elif ft == 4:
            for j in range(rowlen):
                a = row[j - bpp] if j >= bpp else 0
                b = prev[j]
                c = prev[j - bpp] if j >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[j] = (row[j] + pr) & 0xFF
        out.extend(row)
        prev = row
    return bytes(out)


class PDF:
    def __init__(self, data):
        self.data = data
        self.objs = {}      # num -> (dict_str, stream_bytes_raw_or_None)
        self._cache = {}
        self._scan()
        self._expand_objstm()

    def _scan(self):
        for m in re.finditer(rb'(?<![0-9])(\d+)\s+(\d+)\s+obj\b', self.data):
            num = int(m.group(1))
            start = m.end()
            end = self.data.find(b'endobj', start)
            if end == -1:
                end = len(self.data)
            body = self.data[start:end]
            sm = re.search(rb'stream\r?\n', body)
            if sm:
                dct = body[:sm.start()]
                raw = body[sm.end():]
                em = raw.rfind(b'endstream')
                if em != -1:
                    raw = raw[:em]
                self.objs[num] = (dct, raw)
            else:
                self.objs[num] = (body, None)

    def get(self, num):
        return self.objs.get(num)

    def deref(self, token):
        """token: bytes like '12 0 R' or inline object"""
        if token is None:
            return None
        t = token.strip()
        m = re.fullmatch(rb'(\d+)\s+\d+\s+R', t)
        if m:
            o = self.objs.get(int(m.group(1)))
            return o[0] if o else None
        return t

    def stream_of(self, num):
        if num in self._cache:
            return self._cache[num]
        o = self.objs.get(num)
        if not o or o[1] is None:
            self._cache[num] = None
            return None
        dct, raw = o
        out = raw
        if b'FlateDecode' in dct:
            try:
                out = zlib.decompress(raw)
            except Exception:
                try:
                    out = zlib.decompressobj().decompress(raw)
                except Exception:
                    self._cache[num] = None
                    return None
            pm = re.search(rb'/Predictor\s+(\d+)', dct)
            if pm and int(pm.group(1)) >= 10:
                cm = re.search(rb'/Columns\s+(\d+)', dct)
                colm = re.search(rb'/Colors\s+(\d+)', dct)
                bpcm = re.search(rb'/BitsPerComponent\s+(\d+)', dct)
                out = png_predict(out,
                                  int(colm.group(1)) if colm else 1,
                                  int(bpcm.group(1)) if bpcm else 8,
                                  int(cm.group(1)) if cm else 1)
        self._cache[num] = out
        return out

    def _expand_objstm(self):
        for num in list(self.objs.keys()):
            dct, raw = self.objs[num]
            if raw is None or b'/ObjStm' not in dct:
                continue
            data = self.stream_of(num)
            if not data:
                continue
            nm = re.search(rb'/N\s+(\d+)', dct)
            fm = re.search(rb'/First\s+(\d+)', dct)
            if not nm or not fm:
                continue
            n, first = int(nm.group(1)), int(fm.group(1))
            header = data[:first].split()
            pairs = []
            for i in range(n):
                try:
                    pairs.append((int(header[2 * i]), int(header[2 * i + 1])))
                except (IndexError, ValueError):
                    break
            for i, (onum, off) in enumerate(pairs):
                end = first + pairs[i + 1][1] if i + 1 < len(pairs) else len(data)
                if onum not in self.objs:
                    self.objs[onum] = (data[first + off:end], None)


def parse_dict_keys(d):
    """Return top-level /Key -> value-token map (shallow, good enough)."""
    out = {}
    i = 0
    n = len(d)
    while i < n:
        if d[i:i + 1] == b'/':
            j = i + 1
            while j < n and d[j:j + 1] not in b' \t\r\n/[]<>()':
                j += 1
            key = d[i + 1:j]
            k = j
            while k < n and d[k:k + 1] in b' \t\r\n':
                k += 1
            # value
            if d[k:k + 2] == b'<<':
                depth = 0; s = k
                while k < n:
                    if d[k:k + 2] == b'<<': depth += 1; k += 2; continue
                    if d[k:k + 2] == b'>>':
                        depth -= 1; k += 2
                        if depth == 0: break
                        continue
                    k += 1
                out[key] = d[s:k]
            elif d[k:k + 1] == b'[':
                depth = 0; s = k
                while k < n:
                    c = d[k:k + 1]
                    if c == b'[': depth += 1
                    elif c == b']':
                        depth -= 1
                        if depth == 0: k += 1; break
                    k += 1
                out[key] = d[s:k]
            else:
                s = k
                while k < n and d[k:k + 1] not in b'/[]<>\r\n':
                    k += 1
                out[key] = d[s:k].strip()
            i = k
        else:
            i += 1
    return out


def parse_tounicode(data):
    """Parse a ToUnicode CMap stream into {code:int -> str}."""
    cmap = {}
    if not data:
        return cmap
    for blk in re.findall(rb'beginbfchar(.*?)endbfchar', data, re.S):
        for src, dst in re.findall(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>', blk):
            try:
                code = int(src, 16)
                cmap[code] = bytes.fromhex(dst.decode()).decode('utf-16-be', 'ignore')
            except Exception:
                pass
    for blk in re.findall(rb'beginbfrange(.*?)endbfrange', data, re.S):
        for m in re.finditer(rb'<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<([0-9A-Fa-f]+)>|\[(.*?)\])', blk, re.S):
            lo, hi = int(m.group(1), 16), int(m.group(2), 16)
            if m.group(4):
                base = m.group(4)
                try:
                    bval = int(base, 16)
                except Exception:
                    continue
                width = len(base) // 2
                for c in range(lo, min(hi, lo + 65535) + 1):
                    try:
                        cmap[c] = (bval + c - lo).to_bytes(width, 'big').decode('utf-16-be', 'ignore')
                    except Exception:
                        pass
            elif m.group(5) is not None:
                items = re.findall(rb'<([0-9A-Fa-f]+)>', m.group(5))
                for k, it in enumerate(items):
                    try:
                        cmap[lo + k] = bytes.fromhex(it.decode()).decode('utf-16-be', 'ignore')
                    except Exception:
                        pass
    return cmap


def pdf_strings(content):
    """Yield ('font', name) and ('str', bytes) and ('nl', None) tokens from a content stream."""
    i = 0
    n = len(content)
    toks = []
    while i < n:
        c = content[i:i + 1]
        if c == b'(':
            depth = 1
            i += 1
            buf = bytearray()
            while i < n and depth:
                ch = content[i:i + 1]
                if ch == b'\\':
                    nxt = content[i + 1:i + 2]
                    mapping = {b'n': 10, b'r': 13, b't': 9, b'b': 8, b'f': 12,
                               b'(': 40, b')': 41, b'\\': 92}
                    if nxt in mapping:
                        buf.append(mapping[nxt]); i += 2; continue
                    om = re.match(rb'[0-7]{1,3}', content[i + 1:i + 4])
                    if om:
                        buf.append(int(om.group(0), 8) & 0xFF); i += 1 + len(om.group(0)); continue
                    if nxt in (b'\n', b'\r'):
                        i += 2; continue
                    i += 1; continue
                if ch == b'(':
                    depth += 1; buf += ch; i += 1; continue
                if ch == b')':
                    depth -= 1
                    if depth == 0: i += 1; break
                    buf += ch; i += 1; continue
                buf += ch; i += 1
            toks.append(('str', bytes(buf)))
        elif c == b'<' and content[i + 1:i + 2] != b'<':
            j = content.find(b'>', i)
            if j == -1: break
            hx = re.sub(rb'[^0-9A-Fa-f]', b'', content[i + 1:j])
            if len(hx) % 2: hx += b'0'
            try:
                toks.append(('str', bytes.fromhex(hx.decode())))
            except Exception:
                pass
            i = j + 1
        elif c == b'/':
            j = i + 1
            while j < n and content[j:j + 1] not in b' \t\r\n/[]<>()':
                j += 1
            name = content[i + 1:j]
            # "/F2 12 Tf" -- skip whitespace and the size operand before Tf
            if re.match(rb'[\s\d.+-]{0,24}Tf\b', content[j:j + 26]):
                toks.append(('font', name))
            i = j
        elif content[i:i + 2] in (b'Td', b'TD', b'T*') or content[i:i + 3] == b'TJ]':
            toks.append(('nl', None)); i += 2
        elif content[i:i + 2] == b'ET':
            toks.append(('nl', None)); i += 2
        else:
            i += 1
    return toks


# Glyphs from icon/bullet subset fonts that carry no ToUnicode map.
# None of these occur in Turkish prose, so stripping them is safe.
# Conservative: only glyphs that never appear in Turkish prose.
# Turkish letters Ç Ö Ü İ Ş Ğ ç ö ü ı ş ğ are deliberately NOT in this set.
NOISE = re.compile(
    '[�Íà®ª«»ÎÛêï'
    'À-ÆÈÊËÌÏÐÒ-Õ'
    'Ø-ÚÝÞá-æèëìí'
    '\u0080-\u009f\x00-\x08\x0b\x0c\x0e-\x1f]')


def extract(data: bytes) -> str:
    """PDF baytlarından metin. Sayfa başlıklarıyla birlikte döner."""
    pdf = PDF(data)

    # font object -> (two_byte, cmap, simple_encoding)
    font_cmaps = {}
    for num, (dct, raw) in pdf.objs.items():
        if b'/Font' not in dct and b'/BaseFont' not in dct:
            continue
        tu = re.search(rb'/ToUnicode\s+(\d+)\s+\d+\s+R', dct)
        cmap = parse_tounicode(pdf.stream_of(int(tu.group(1)))) if tu else {}
        two_byte = bool(re.search(rb'/Subtype\s*/Type0', dct) or
                        re.search(rb'/Encoding\s*/Identity-H', dct))
        enc = 'cp1252' if re.search(rb'/WinAnsiEncoding', dct) else 'latin-1'
        font_cmaps[num] = (two_byte, cmap, enc)

    # page objects in tree order
    pages = []
    seen = set()

    def walk(num, depth=0):
        if num in seen or depth > 60:
            return
        seen.add(num)
        o = pdf.objs.get(num)
        if not o:
            return
        dct = o[0]
        if b'/Type' in dct and re.search(rb'/Type\s*/Pages', dct):
            kids = re.search(rb'/Kids\s*\[(.*?)\]', dct, re.S)
            if kids:
                for km in re.finditer(rb'(\d+)\s+\d+\s+R', kids.group(1)):
                    walk(int(km.group(1)), depth + 1)
        elif re.search(rb'/Type\s*/Page\b', dct):
            pages.append(num)

    root = None
    for m in re.finditer(rb'/Type\s*/Catalog', data):
        pass
    for num, (dct, raw) in pdf.objs.items():
        if re.search(rb'/Type\s*/Catalog', dct):
            pm = re.search(rb'/Pages\s+(\d+)\s+\d+\s+R', dct)
            if pm:
                root = int(pm.group(1))
                break
    if root is not None:
        walk(root)
    if not pages:
        pages = sorted(n for n, (d, r) in pdf.objs.items() if re.search(rb'/Type\s*/Page\b', d))

    out = []
    for idx, pnum in enumerate(pages, 1):
        dct = pdf.objs[pnum][0]
        # resources (may be a ref)
        res = None
        rm = re.search(rb'/Resources\s+(\d+)\s+\d+\s+R', dct)
        if rm:
            ro = pdf.objs.get(int(rm.group(1)))
            res = ro[0] if ro else None
        else:
            rm2 = re.search(rb'/Resources\s*(<<.*)', dct, re.S)
            if rm2:
                res = rm2.group(1)
        name2cmap = {}
        if res:
            fm = re.search(rb'/Font\s*(?:(\d+)\s+\d+\s+R|(<<))', res)
            fontdict = None
            if fm and fm.group(1):
                fo = pdf.objs.get(int(fm.group(1)))
                fontdict = fo[0] if fo else None
            elif fm:
                s = fm.start(2); depth = 0; k = s
                while k < len(res):
                    if res[k:k + 2] == b'<<': depth += 1; k += 2; continue
                    if res[k:k + 2] == b'>>':
                        depth -= 1; k += 2
                        if depth == 0: break
                        continue
                    k += 1
                fontdict = res[s:k]
            if fontdict:
                for fmm in re.finditer(rb'/([^\s/\[\]<>()]+)\s+(\d+)\s+\d+\s+R', fontdict):
                    name2cmap[fmm.group(1)] = font_cmaps.get(
                        int(fmm.group(2)), (False, {}, 'latin-1'))

        # contents
        content = b''
        cm = re.search(rb'/Contents\s+(\d+)\s+\d+\s+R', dct)
        if cm:
            content = pdf.stream_of(int(cm.group(1))) or b''
        else:
            cm2 = re.search(rb'/Contents\s*\[(.*?)\]', dct, re.S)
            if cm2:
                for km in re.finditer(rb'(\d+)\s+\d+\s+R', cm2.group(1)):
                    content += (pdf.stream_of(int(km.group(1))) or b'') + b'\n'
        if not content:
            continue

        cur = (False, {}, 'latin-1')
        line = []
        lines = []
        for kind, val in pdf_strings(content):
            if kind == 'font':
                cur = name2cmap.get(val, (False, {}, 'latin-1'))
            elif kind == 'nl':
                if line:
                    lines.append(''.join(line)); line = []
            else:
                two_byte, cmap, enc = cur
                if two_byte:
                    s = ''.join(cmap.get(int.from_bytes(val[i:i + 2], 'big'), '�')
                                for i in range(0, len(val) - 1, 2))
                elif cmap:
                    s = ''.join(cmap.get(b, bytes([b]).decode(enc, 'replace')) for b in val)
                else:
                    s = val.decode(enc, 'replace')
                line.append(s)
        if line:
            lines.append(''.join(line))
        cleaned = []
        for l in lines:
            l = NOISE.sub('', l).rstrip()
            if l.strip():
                cleaned.append(l)
        out.append(f"\n\n===== SAYFA {idx} =====\n" + '\n'.join(cleaned))
    return f"[toplam {len(pages)} sayfa]" + ''.join(out)
