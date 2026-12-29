"""Catálogos de ejemplo: puertos con código UN/LOCODE, navieras y tipos de contenedor."""

# Nombre del puerto -> (código UN/LOCODE, país)
PUERTOS = {
    "callao": ("PECLL", "Perú"),
    "paita": ("PEPAI", "Perú"),
    "matarani": ("PEMRI", "Perú"),
    "chancay": ("PECHY", "Perú"),
    "shanghai": ("CNSHA", "China"),
    "ningbo": ("CNNGB", "China"),
    "shenzhen": ("CNSZX", "China"),
    "busan": ("KRPUS", "Corea del Sur"),
    "yokohama": ("JPYOK", "Japón"),
    "rotterdam": ("NLRTM", "Países Bajos"),
    "valencia": ("ESVLC", "España"),
    "hamburg": ("DEHAM", "Alemania"),
    "manzanillo": ("MXZLO", "México"),
    "long beach": ("USLGB", "Estados Unidos"),
    "houston": ("USHOU", "Estados Unidos"),
    "philadelphia": ("USPHL", "Estados Unidos"),
    "santos": ("BRSSZ", "Brasil"),
    "san antonio": ("CLSAI", "Chile"),
    "guayaquil": ("ECGYE", "Ecuador"),
    "cartagena": ("COCTG", "Colombia"),
    "buenaventura": ("COBUN", "Colombia"),
    "balboa": ("PABLB", "Panamá"),
    "lirquen": ("CLLQN", "Chile"),
    "antwerp": ("BEANR", "Bélgica"),
}

# Puertos que el generador usa como origen o destino (los demás solo aparecen en correos manuales)
PUERTOS_PERU = ["Callao", "Paita", "Matarani", "Chancay"]
PUERTOS_MUNDO = ["Shanghai", "Ningbo", "Shenzhen", "Busan", "Yokohama", "Rotterdam", "Valencia",
                 "Hamburg", "Manzanillo", "Long Beach", "Houston", "Philadelphia", "Santos",
                 "San Antonio", "Guayaquil", "Cartagena", "Buenaventura"]
PUERTOS_TRANSBORDO = ["Balboa", "Cartagena", "Manzanillo", "Busan", "Buenaventura"]

NAVIERAS = ["Maersk", "MSC", "CMA CGM", "Hapag-Lloyd", "ONE", "Evergreen", "COSCO",
            "ZIM", "HMM", "Yang Ming"]

# Nombres de naves inventados
NAVES = ["ANDES STAR", "PACIFIC DAWN", "SANTA ROSA EXPRESS", "MERIDIAN BAY", "NORDIC HARMONY",
         "CORAL TRADER", "SILVER HORIZON", "INCA SPIRIT", "BLUE CONDOR", "ATLANTIC PEARL",
         "OCEAN LANTERN", "SOUTHERN CROSS", "JADE FORTUNE", "MISTRAL BRIDGE", "GOLDEN TERN"]

# Tipo normalizado -> código ISO 6346 de tamaño y tipo
TIPOS_ISO = {"20DV": "22G1", "40DV": "42G1", "40HC": "45G1", "20RF": "22R1", "40RF": "45R1"}

# Cómo se escribe cada tipo en los correos (tamaño, clase)
ALIAS_CLASE = {"DV": ["DV", "GP", "ST", "DC"], "HC": ["HC", "HQ"], "RF": ["RF", "RH", "REEFER"]}
