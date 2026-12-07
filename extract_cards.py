"""Wyciąga linki z pliku WorkshopUpload (Tabletop Simulator BSON),
pobiera arkusze kart z Imgur i tnie je na 110 pojedynczych plików JPG
w folderze static/cards/ z czytelnie nazwanymi kartami.
"""
import os
import struct
import urllib.request
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
WORKSHOP_PATH = os.path.join(ROOT, "WorkshopUpload")
OUT_DIR = os.path.join(ROOT, "static", "cards")

CARD_MAP = {
    # Deck 5: 24 organy (6x4)
    500: "organ_bladder",
    501: "organ_bones",
    502: "organ_brain",
    503: "organ_esophagus",
    504: "organ_lungs",
    505: "organ_gallbladder",
    506: "organ_heart",
    507: "organ_skin",
    508: "organ_liver",
    509: "organ_kidneys",
    510: "organ_teeth",
    511: "organ_nose",
    512: "organ_pancreas",
    513: "organ_stomach",
    514: "organ_spleen",
    515: "organ_eyes",
    516: "organ_bowels",
    517: "organ_thyroid",
    518: "organ_tonsils",
    519: "organ_trachea",
    520: "organ_appendix",
    521: "organ_skeletal_muscles",
    522: "organ_tongue",
    523: "organ_wild",
    # Deck 6: 70 kart ataku i akcji (10x7)
    600: "acne",
    601: "appendicitis",
    602: "arrhythmia",
    603: "asthma",
    604: "benign_tumor",
    605: "botched_surgery",
    606: "by_the_book",
    607: "calcium_stones",
    608: "cancer",
    609: "cavity",
    610: "chart_mix_up",
    611: "chronic_strep_throat",
    612: "cirrhosis",
    613: "clinical_audit",
    614: "common_cold",
    615: "congestion",
    616: "conjunctivitis",
    617: "contagious",
    618: "ruptured_appendix",
    619: "scalding_coffee",
    620: "crohns",
    621: "day_old_burrito",
    622: "diabetes",
    623: "enamel_erosion",
    624: "esophageal_stricture",
    625: "fatty_liver",
    626: "foreign_object_in_eye",
    627: "gallstones",
    628: "heart_attack",
    629: "heartburn",
    630: "hepatosplenomegaly",
    631: "hypersplenism",
    632: "hyperthyroidism",
    633: "hypochondria",
    634: "ibs_d",
    635: "immunity_boost",
    636: "sedate",
    637: "situs_inversus",
    638: "stomach_ulcer",
    639: "stroke",
    640: "infection",
    641: "inflamed_taste_bud",
    642: "its_alive",
    643: "kidney_donor",
    644: "lacerated_spleen",
    645: "love",
    646: "malpractice",
    647: "medical_miracle",
    648: "medicine",
    649: "thyroiditis",
    650: "mental_illness",
    651: "metastasis",
    652: "tonsillitis",
    653: "muscle_contusion",
    654: "muscular_dystrophy",
    655: "narcolepsy",
    656: "tonsil_stones",
    657: "total_colectomy",
    658: "transplant",
    659: "upper_respiratory_infection",
    660: "necrosis",
    661: "neglect",
    662: "nosebleed",
    663: "osteoporosis",
    664: "outbreak",
    665: "overactive_bladder",
    666: "pancreatitis",
    667: "poisoned",
    668: "psoriasis",
    669: "research",
    # Deck 7: 3 karty (5x2)
    700: "walking_pneumonia",
    701: "vaccine",
    702: "vomit",
    # Deck 8: 11 kart (6x2)
    800: "fracture",
    801: "urinary_tract_infection",
    802: "hemorrhage",
    803: "tendonitis",
    804: "tracheal_stenosis",
    805: "hypothyroidism",
    806: "glaucoma",
    807: "biliary_dyskinesia",
    808: "cryopreservation",
    809: "cystic_fibrosis",
    810: "multiple_sclerosis",
}

TARGET_SIZE = (360, 504)


def decode_bson(buf, offset=0):
    size = struct.unpack_from("<i", buf, offset)[0]
    end = offset + size
    pos = offset + 4
    doc = {}
    while pos < end - 1:
        etype = buf[pos]
        pos += 1
        nul = buf.index(0, pos)
        key = buf[pos:nul].decode("utf-8", "replace")
        pos = nul + 1
        if etype == 0x01:
            val = struct.unpack_from("<d", buf, pos)[0]
            pos += 8
        elif etype == 0x02:
            slen = struct.unpack_from("<i", buf, pos)[0]
            pos += 4
            val = buf[pos:pos + slen - 1].decode("utf-8", "replace")
            pos += slen
        elif etype == 0x03:
            val, pos = decode_bson(buf, pos)
        elif etype == 0x04:
            arr_doc, pos = decode_bson(buf, pos)
            val = [arr_doc[str(i)] for i in range(len(arr_doc))]
        elif etype == 0x05:
            blen = struct.unpack_from("<i", buf, pos)[0]
            pos += 5 + blen
            val = None
        elif etype == 0x08:
            val = bool(buf[pos])
            pos += 1
        elif etype == 0x0A:
            val = None
        elif etype == 0x10:
            val = struct.unpack_from("<i", buf, pos)[0]
            pos += 4
        elif etype == 0x12:
            val = struct.unpack_from("<q", buf, pos)[0]
            pos += 8
        else:
            raise ValueError(f"Unsupported BSON type 0x{etype:02x}")
        doc[key] = val
    return doc, end


def fetch_image(url, cache_dir=None):
    if cache_dir:
        fn = os.path.join(cache_dir, os.path.basename(url))
        if os.path.isfile(fn):
            return Image.open(fn).convert("RGB")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        fn = os.path.join(cache_dir, os.path.basename(url))
        with open(fn, "wb") as f:
            f.write(raw)
        return Image.open(fn).convert("RGB")
    from io import BytesIO
    return Image.open(BytesIO(raw)).convert("RGB")


def main():
    with open(WORKSHOP_PATH, "rb") as f:
        doc, _ = decode_bson(f.read(), 0)

    decks = {}
    for obj in doc.get("ObjectStates", []):
        for dkey, dinfo in (obj.get("CustomDeck") or {}).items():
            decks[int(dkey)] = dinfo

    print(f"Znaleziono {len(decks)} arkusze talii w WorkshopUpload:")
    for dk, di in sorted(decks.items()):
        print(f"  Deck {dk}: Face={di['FaceURL']} ({di['NumWidth']}x{di['NumHeight']}), Back={di['BackURL']}")

    os.makedirs(OUT_DIR, exist_ok=True)
    cache_dir = os.path.join(OUT_DIR, "_raw_sheets")
    os.makedirs(cache_dir, exist_ok=True)

    # Zapisz rewersy talii (Organy oraz Atak)
    organ_back = fetch_image(decks[5]["BackURL"], cache_dir).resize(TARGET_SIZE, Image.Resampling.LANCZOS)
    organ_back.save(os.path.join(OUT_DIR, "back_organ.jpg"), quality=90, optimize=True)

    attack_back = fetch_image(decks[6]["BackURL"], cache_dir).resize(TARGET_SIZE, Image.Resampling.LANCZOS)
    attack_back.save(os.path.join(OUT_DIR, "back_attack.jpg"), quality=90, optimize=True)

    saved = 2
    for dk, di in sorted(decks.items()):
        sheet = fetch_image(di["FaceURL"], cache_dir)
        W, H = sheet.size
        nw, nh = di["NumWidth"], di["NumHeight"]
        cw, ch = W / nw, H / nh
        # Delikatne przycięcie 1% z brzegów komórki usuwa artefakty sąsiednich kart ze skanu
        pad_x = max(1, round(cw * 0.012))
        pad_y = max(1, round(ch * 0.010))
        for idx in range(nw * nh):
            cid = dk * 100 + idx
            if cid not in CARD_MAP:
                continue
            r, c = divmod(idx, nw)
            x0 = round(c * cw) + pad_x
            y0 = round(r * ch) + pad_y
            x1 = round((c + 1) * cw) - pad_x
            y1 = round((r + 1) * ch) - pad_y
            tile = sheet.crop((x0, y0, x1, y1))
            was_small = tile.width < 300
            tile = tile.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
            if was_small:
                tile = tile.filter(ImageFilter.UnsharpMask(radius=1.0, percent=75, threshold=2))
            out_path = os.path.join(OUT_DIR, f"{CARD_MAP[cid]}.jpg")
            tile.save(out_path, quality=90, optimize=True)
            saved += 1

    # Usuń tymczasowy cache surowych arkuszy, by w static/cards/ były wyłącznie pojedyncze karty
    for fn in os.listdir(cache_dir):
        os.remove(os.path.join(cache_dir, fn))
    os.rmdir(cache_dir)

    print(f"Gotowe! Zapisano {saved} pojedynczych kart w: {OUT_DIR}")


if __name__ == "__main__":
    main()
