import csv
from pathlib import Path

csv_path = Path(__file__).resolve().parents[1] / "data" / "bist_symbols.csv"

# Predefined mappings
sector_map = {
    # Banks
    "AKBNK": "Bankacılık", "GARAN": "Bankacılık", "HALKB": "Bankacılık", "ISCTR": "Bankacılık", 
    "VAKBN": "Bankacılık", "YKBNK": "Bankacılık", "SKBNK": "Bankacılık", "ALBRK": "Bankacılık", 
    "ICBCT": "Bankacılık", "TSKB": "Bankacılık",
    # Holdings
    "KCHOL": "Holding", "SAHOL": "Holding", "DOHOL": "Holding", "AGHOL": "Holding", 
    "TAVHL": "Holding", "NTHOL": "Holding", "GSDHO": "Holding", "GLYHO": "Holding", 
    "IEYHO": "Holding", "BINHO": "Holding", "AVHOL": "Holding", "ARSAN": "Holding", 
    "BERA": "Holding", "DENGE": "Holding", "HEDEF": "Holding", "INVEO": "Holding", 
    "KLRHO": "Holding", "LRSHO": "Holding", "LYDHO": "Holding", "MARKA": "Holding", 
    "METRO": "Holding", "OTTO": "Holding", "PAHOL": "Holding", "POLHO": "Holding", 
    "RALYH": "Holding", "TEHOL": "Holding", "VERUS": "Holding", "YESIL": "Holding", 
    "GLRYH": "Holding", "GRTHO": "Holding", "MARMR": "Holding", "DERHL": "Holding", 
    "DUNYH": "Holding",
    # Defense/Aerospace
    "ASELS": "Savunma", "SDTTR": "Savunma", "PAPIL": "Savunma", "ALTNY": "Savunma",
    # Airlines/Tourism
    "THYAO": "Ulaştırma", "PGSUS": "Ulaştırma",
    # Automotive
    "FROTO": "Otomotiv", "TOASO": "Otomotiv", "DOAS": "Otomotiv", "KARSN": "Otomotiv", 
    "ASUZU": "Otomotiv", "OTKAR": "Otomotiv", "TTRAK": "Otomotiv", "BORLS": "Otomotiv", 
    "BEYAZ": "Otomotiv", "ESCAR": "Otomotiv",
    # Energy
    "TUPRS": "Enerji", "AKSEN": "Enerji", "AKENR": "Enerji", "ENKAI": "Enerji", 
    "ENJSA": "Enerji", "AYDEM": "Enerji", "AYEN": "Enerji", "GWIND": "Enerji", 
    "ZOREN": "Enerji", "AKFYE": "Enerji", "BIOEN": "Enerji", "CWENE": "Enerji", 
    "EUPWR": "Enerji", "ENDAE": "Enerji", "ENERY": "Enerji", "HUNER": "Enerji", 
    "SAYAS": "Enerji", "MAGEN": "Enerji", "MOGAN": "Enerji", "TATEN": "Enerji", 
    "TRENJ": "Enerji", "NATEN": "Enerji", "MANAS": "Enerji", "ARASE": "Enerji", 
    "ESEN": "Enerji", "ECOGR": "Enerji", "CONSE": "Enerji", "ODAS": "Enerji", 
    "BIGEN": "Enerji", "AKSUE": "Enerji", "CANTE": "Enerji", "CATES": "Enerji", 
    "KLYPV": "Enerji", "SMRTG": "Enerji", "YEOTK": "Enerji", "ORGE": "Enerji", 
    "BESTE": "Enerji", "ARFYE": "Enerji", "IZENR": "Enerji", "LMKDC": "Enerji", 
    "LYDYE": "Enerji", "RUZYE": "Enerji", "YAYLA": "Enerji",
    # Steel/Metal
    "EREGL": "Metal", "ISDMR": "Metal", "KRDMD": "Metal", "BRSAN": "Metal", 
    "CELHA": "Metal", "DMSAS": "Metal", "EKDMR": "Metal", "CEMTS": "Metal", 
    "CEMAS": "Metal", "IZMDC": "Metal", "KCAER": "Metal", "TUCLK": "Metal", 
    "KOCMT": "Metal", "ERCB": "Metal", "BURCE": "Metal", "BMSTL": "Metal", 
    "SARKY": "Metal", "MEGMT": "Metal", "OZYSR": "Metal", "YKSLN": "Metal",
    # Banking/Finance
    "GARFA": "Finans", "VAKFA": "Finans", "LIDFA": "Finans", "ULUFA": "Finans", 
    "ISFIN": "Finans", "VAKFN": "Finans", "GEDIK": "Finans", "ISMEN": "Finans", 
    "OSMEN": "Finans", "SKYMD": "Finans", "TERA": "Finans", "OYYAT": "Finans", 
    "GLCVY": "Finans", "SMRVA": "Finans", "BRKVY": "Finans", "UNLU": "Finans", 
    "DSTKF": "Finans", "INFO": "Finans", "EFOR": "Finans", "KTLEV": "Finans",
    # Retail/Commerce
    "BIMAS": "Perakende", "SOKM": "Perakende", "CRFSA": "Perakende", "MGROS": "Perakende", 
    "TKNSA": "Perakende", "EBEBK": "Perakende", "KOTON": "Perakende", "MAVI": "Perakende", 
    "DAGI": "Perakende", "SUWEN": "Perakende", "VAKKO": "Perakende", "DESA": "Perakende", 
    "MOPAS": "Perakende", "KIMMR": "Perakende",
    # Construction/Real Estate
    "EKGYO": "Gayrimenkul", "HLGYO": "Gayrimenkul", "VKGYO": "Gayrimenkul", "ISGYO": "Gayrimenkul", 
    "DZGYO": "Gayrimenkul", "TRGYO": "Gayrimenkul", "SNGYO": "Gayrimenkul", "KGYO": "Gayrimenkul", 
    "RYGYO": "Gayrimenkul", "OZKGY": "Gayrimenkul", "AAGYO": "Gayrimenkul", "ADGYO": "Gayrimenkul", 
    "ALGYO": "Gayrimenkul", "AKFGY": "Gayrimenkul", "AKSGY": "Gayrimenkul", "AHSGY": "Gayrimenkul", 
    "ASGYO": "Gayrimenkul", "AVGYO": "Gayrimenkul", "AVPGY": "Gayrimenkul", "BEGYO": "Gayrimenkul", 
    "DAPGM": "Gayrimenkul", "EDIP": "Gayrimenkul", "EGEGY": "Gayrimenkul", "EYGYO": "Gayrimenkul", 
    "FZLGY": "Gayrimenkul", "KLGYO": "Gayrimenkul", "KRGYO": "Gayrimenkul", "KZBGY": "Gayrimenkul", 
    "KZGYO": "Gayrimenkul", "LXGYO": "Gayrimenkul", "MHRGY": "Gayrimenkul", "MRGYO": "Gayrimenkul", 
    "MSGYO": "Gayrimenkul", "NUGYO": "Gayrimenkul", "OZGYO": "Gayrimenkul", "PAGYO": "Gayrimenkul", 
    "PEKGY": "Gayrimenkul", "PSGYO": "Gayrimenkul", "RGYAS": "Gayrimenkul", "SEGYO": "Gayrimenkul", 
    "SVGYO": "Gayrimenkul", "SRVGY": "Gayrimenkul", "SURGY": "Gayrimenkul", "VRGYO": "Gayrimenkul", 
    "YGGYO": "Gayrimenkul", "ZERGY": "Gayrimenkul", "ZGYO": "Gayrimenkul", "ZRGYO": "Gayrimenkul", 
    "BASGZ": "Gayrimenkul",
    # Food/Beverage
    "AEFES": "Gıda/İçecek", "CCOLA": "Gıda/İçecek", "ULKER": "Gıda/İçecek", "TATGD": "Gıda/İçecek", 
    "BANVT": "Gıda/İçecek", "PETUN": "Gıda/İçecek", "PNSUT": "Gıda/İçecek", "TBORG": "Gıda/İçecek", 
    "EKSUN": "Gıda/İçecek", "PINSU": "Gıda/İçecek", "KRSTL": "Gıda/İçecek", "FADE": "Gıda/İçecek", 
    "PENGD": "Gıda/İçecek", "DARDL": "Gıda/İçecek", "SELVA": "Gıda/İçecek", "SOKE": "Gıda/İçecek", 
    "MERKO": "Gıda/İçecek", "GOKNR": "Gıda/İçecek", "MEYSU": "Gıda/İçecek", "TABGD": "Gıda/İçecek", 
    "ETILR": "Gıda/İçecek", "FRIGO": "Gıda/İçecek", "SEGMN": "Gıda/İçecek", "COLA": "Gıda/İçecek",
    "OFSYM": "Gıda/İçecek", "OZSUB": "Gıda/İçecek", "AVOD": "Gıda/İçecek", "BALSU": "Gıda/İçecek", 
    "BESLR": "Gıda/İçecek", "ELITE": "Gıda/İçecek", "DMRGD": "Gıda/İçecek", "GUNDG": "Gıda/İçecek", 
    "TUKAS": "Gıda/İçecek", "YAPRK": "Gıda/İçecek", "YYLGD": "Gıda/İçecek", "ARMGD": "Gıda/İçecek", 
    "ALKLC": "Gıda/İçecek", "KNFRT": "Gıda/İçecek", "KRVGD": "Gıda/İçecek", "BORSK": "Gıda/İçecek", 
    "KAYSE": "Gıda/İçecek", "KTSKR": "Gıda/İçecek", "OBAMS": "Gıda/İçecek",
    # Telecom/IT
    "TCELL": "Teknoloji", "TTKOM": "Teknoloji", "LOGO": "Teknoloji", "NETAS": "Teknoloji", 
    "ARENA": "Teknoloji", "INDES": "Teknoloji", "DGATE": "Teknoloji", "KAREL": "Teknoloji", 
    "SMART": "Teknoloji", "HTTBT": "Teknoloji", "KRONT": "Teknoloji", "KFEIN": "Teknoloji", 
    "NETCD": "Teknoloji", "FONET": "Teknoloji", "LINK": "Teknoloji", "FORTE": "Teknoloji", 
    "MTRKS": "Teknoloji", "PENTA": "Teknoloji", "VBTYZ": "Teknoloji", "ARDYZ": "Teknoloji", 
    "ATATP": "Teknoloji", "EDATA": "Teknoloji", "ESCOM": "Teknoloji", "EKOS": "Teknoloji", 
    "INGRM": "Teknoloji", "MACKO": "Teknoloji", "MOBTL": "Teknoloji", "PCILT": "Teknoloji", 
    "REEDR": "Teknoloji", "ODINE": "Teknoloji", "ONRYT": "Teknoloji", "BIGTK": "Teknoloji", 
    "MIATK": "Teknoloji", "AZTEK": "Teknoloji", "PATEK": "Teknoloji", "BIGCH": "Teknoloji",
    # Insurance
    "AKGRT": "Sigorta", "ANSGR": "Sigorta", "TURSG": "Sigorta", "RAYSG": "Sigorta", 
    "AGESA": "Sigorta", "ANHYT": "Sigorta",
    # Cement/Glass
    "SISE": "Çimento/Cam", "CIMSA": "Çimento/Cam", "AKCNS": "Çimento/Cam", "NUHCM": "Çimento/Cam", 
    "BSOKE": "Çimento/Cam", "BTCIM": "Çimento/Cam", "BUCIM": "Çimento/Cam", "OYAKC": "Çimento/Cam", 
    "GOLTS": "Çimento/Cam", "KONYA": "Çimento/Cam", "AFYON": "Çimento/Cam", "CMBTN": "Çimento/Cam", 
    "CGCAM": "Çimento/Cam", "USAK": "Çimento/Cam", "SERNT": "Çimento/Cam", "QUAGR": "Çimento/Cam", 
    "KLSER": "Çimento/Cam", "KUTPO": "Çimento/Cam",
    # Chemicals/Plastics
    "PETKM": "Kimya", "ALKIM": "Kimya", "HEKTS": "Kimya", "BAGFS": "Kimya", 
    "EGGUB": "Kimya", "SASA": "Kimya", "DYOBY": "Kimya", "MRSHL": "Kimya", 
    "GUBRF": "Kimya", "TARKM": "Kimya", "GENIL": "Kimya", "GENKM": "Kimya", 
    "MERCN": "Kimya", "ALKA": "Kimya", "BLUME": "Kimya", "BAHKM": "Kimya", 
    "SANFM": "Kimya", "KMPUR": "Kimya", "KLKIM": "Kimya", "EPLAS": "Kimya", 
    "KRPLS": "Kimya", "FRMPL": "Kimya", "TMPOL": "Kimya", "TEZOL": "Kimya", 
    "KOPOL": "Kimya",
    # Textile/Clothing
    "MNDRS": "Tekstil", "SKTAS": "Tekstil", "BOSSA": "Tekstil", "SUNTK": "Tekstil", 
    "YUNSA": "Tekstil", "HATEK": "Tekstil", "ARTMS": "Tekstil", "RUBNS": "Tekstil",
    # Logistics/Transport
    "RYSAS": "Lojistik", "CLEBI": "Lojistik", "HOROZ": "Lojistik", "PASEU": "Lojistik", 
    "HRKET": "Lojistik", "GRSEL": "Lojistik", "DCTTR": "Lojistik",
    # Sports
    "BJKAS": "Spor", "GSRAY": "Spor", "FENER": "Spor", "TSPOR": "Spor",
    # Health
    "MPARK": "Sağlık", "ECILC": "Sağlık", "DEVA": "Sağlık", "LKMNH": "Sağlık", 
    "MEDTR": "Sağlık", "SELEC": "Sağlık", "ONCSM": "Sağlık", "RTALB": "Sağlık", 
    "ANGEN": "Sağlık",
    # Paper/Packaging
    "KARTN": "Kağıt/Ambalaj", "KONKA": "Kağıt/Ambalaj", "LILAK": "Kağıt/Ambalaj", 
    "BARMA": "Kağıt/Ambalaj", "BNTAS": "Kağıt/Ambalaj", "DURDO": "Kağıt/Ambalaj", 
    "GEDZA": "Kağıt/Ambalaj", "GIPTA": "Kağıt/Ambalaj",
    # Mining
    "CVKMD": "Madencilik", "TRALT": "Madencilik", "TRMET": "Madencilik", "MARBL": "Madencilik", 
    "VSNMD": "Madencilik", "PRKME": "Madencilik",
    # Electronics/Appliance
    "ARCLK": "Elektronik", "VESBE": "Elektronik", "VESTL": "Elektronik", "ARZUM": "Elektronik", 
    "EMPAE": "Elektronik", "EMKEL": "Elektronik", "GEREL": "Elektronik", "GESAN": "Elektronik", 
    "ALCTL": "Elektronik", "PRKAB": "Elektronik", "ANELE": "Elektronik", "BFREN": "Elektronik", 
    "FMIZP": "Elektronik", "FORMT": "Elektronik",
    # White Goods / HVAC
    "KLMSN": "Elektronik", "ALCAR": "Elektronik", "SNICA": "Elektronik",
    # Media
    "HURGZ": "Medya", "IHGZT": "Medya", "IHAAS": "Medya",
    # Tourism/Hotels
    "MAALT": "Turizm", "AYCES": "Turizm", "MERIT": "Turizm", "PKENT": "Turizm", 
    "PLTUR": "Turizm", "MARTI": "Turizm", "ATATR": "Turizm", "TEKTU": "Turizm", 
    "GZNMI": "Turizm", "LIDER": "Turizm",
    # Investment/VC
    "ISGSY": "Finans", "GOZDE": "Finans", "HDFGS": "Finans", "ICUGS": "Finans", 
    "BULGS": "Finans", "PRDGS": "Finans", "VERTU": "Finans",
    # Machinery/Industrial
    "GLRMK": "Sanayi/Makine", "BIENY": "Sanayi/Makine", "DOFER": "Sanayi/Makine", 
    "KAPLM": "Sanayi/Makine", "BMSCH": "Sanayi/Makine", "BVSAN": "Sanayi/Makine", 
    "ISKPL": "Sanayi/Makine", "IMASM": "Sanayi/Makine", "HKTM": "Sanayi/Makine", 
    "MAKIM": "Sanayi/Makine", "MAKTK": "Sanayi/Makine", "PARSN": "Sanayi/Makine", 
    "JANTS": "Sanayi/Makine", "KATMR": "Sanayi/Makine", "DITAS": "Sanayi/Makine", 
    "BAYRK": "Sanayi/Makine", "POLTK": "Sanayi/Makine", "BOBET": "Sanayi/Makine", 
    "GOODY": "Sanayi/Makine", "KBORU": "Sanayi/Makine", "SAFKR": "Sanayi/Makine"
}

with open(csv_path, mode="r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    rows = list(reader)

enriched = []
for row in rows:
    sym = row["symbol"].strip().upper()
    name = row["name"].strip().upper()
    sector = row["sector"]
    
    if sym in sector_map:
        row["sector"] = sector_map[sym]
    elif "ENERJI" in name or "ENERJİ" in name:
        row["sector"] = "Enerji"
    elif "GIDA" in name or "SEKER" in name or "ŞEKER" in name:
        row["sector"] = "Gıda/İçecek"
    elif "GMYO" in name or "GYO" in name or "GAYRIMENKUL" in name or "GAYRİMENKUL" in name:
        row["sector"] = "Gayrimenkul"
    elif "HOLDING" in name or "HOLDİNG" in name or name.endswith(" HOL."):
        row["sector"] = "Holding"
    elif "BANK" in name:
        row["sector"] = "Bankacılık"
    elif "SIGORTA" in name or "SİGORTA" in name or "EMEKLILIK" in name or "EMEKLİLİK" in name:
        row["sector"] = "Sigorta"
    elif "OTOMOTIV" in name or "OTOMOTİV" in name or "TASIT" in name or "TAŞIT" in name:
        row["sector"] = "Otomotiv"
    elif "TEKSTIL" in name or "TEKSTİL" in name or "GIYIM" in name or "GİYİM" in name:
        row["sector"] = "Tekstil"
    elif "YAZILIM" in name or "TEKNOLOJI" in name or "TEKNOLOJİ" in name or "BILISIM" in name or "BİLİŞİM" in name or "ILETISIM" in name or "İLETİŞİM" in name:
        row["sector"] = "Teknoloji"
    elif "TURIZM" in name or "TURİZM" in name or "OTEL" in name:
        row["sector"] = "Turizm"
    elif "MADEN" in name or "MERMER" in name:
        row["sector"] = "Madencilik"
    elif "CELIK" in name or "ÇELİK" in name or "DEMIR" in name or "DEMİR" in name or "METAL" in name:
        row["sector"] = "Metal"
    elif "CIMENTO" in name or "ÇİMENTO" in name or "CAM" in name or "PORSELEN" in name:
        row["sector"] = "Çimento/Cam"
    elif "KIMYA" in name or "BOYA" in name or "PLASTIK" in name or "PLASTİK" in name or "POLIMER" in name:
        row["sector"] = "Kimya"
    elif "KAGIT" in name or "KAĞIT" in name or "AMBALAJ" in name:
        row["sector"] = "Kağıt/Ambalaj"
    elif "FAKTORING" in name or "FAKTORİNG" in name or "FINANS" in name or "FİNANS" in name or "MENKUL" in name or "PORTFOY" in name or "PORTFÖY" in name:
        row["sector"] = "Finans"
    elif "SAGLIK" in name or "SAĞLIK" in name or "ILAC" in name or "İLAÇ" in name or "TIBBI" in name or "TIBBİ" in name or "BIYO" in name or "BİYO" in name:
        row["sector"] = "Sağlık"
    elif "DEMIR" in name or "DEMİR" in name or "INSAAT" in name or "İNŞAAT" in name or "MAKINE" in name or "MAKİNE" in name:
        row["sector"] = "Sanayi/Makine"
    else:
        row["sector"] = "Sanayi/Makine"
        
    enriched.append(row)

with open(csv_path, mode="w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=reader.fieldnames)
    writer.writeheader()
    writer.writerows(enriched)

print("Enriched BIST sectors successfully.")
