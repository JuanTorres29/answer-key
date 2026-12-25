"""Data behind the published examples.

Small tables are typed here as their sources print them. The three larger data sets are
not ours to redistribute: they are downloaded once from where their authors keep them
and checked against a fingerprint.
"""

import csv
import gzip
import hashlib
import io
import pathlib
import tarfile
import urllib.error
import urllib.request
import warnings

import numpy as np

CACHE = pathlib.Path(__file__).resolve().parent.parent / ".cache"

DOWNLOADS = {
    "petersen": (
        "https://www.kellogg.northwestern.edu/faculty/petersen/htm/papers/se/test_data.txt",
        "95c88bd44595dd9bca3d45a8ed9457faf5bde6fa54f2cdbe678c284b87c35f44",
    ),
    "idle2": (
        "https://www.stata-press.com/data/r18/idle2.dta",
        "c6960c74692ef1bf9cce7080b4b8a69beb2464fc2c2729b0ac9a3ff42be17271",
    ),
    "survey": (
        "https://cran.r-project.org/src/contrib/survey_4.5.tar.gz",
        "8a2ab01759f9acf6000274255edf00e342dfbf320a39fb76d42594e4d262b519",
    ),
}

# Weeks in remission, Freireich et al. (1963): time, 1 = relapsed / 0 = still in remission.
SIX_MP = [
    (6, 1), (6, 1), (6, 1), (6, 0), (7, 1), (9, 0), (10, 1), (10, 0), (11, 0), (13, 1),
    (16, 1), (17, 0), (19, 0), (20, 0), (22, 1), (23, 1), (25, 0), (32, 0), (32, 0),
    (34, 0), (35, 0),
]
PLACEBO = [1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23]

# Six subjects scored by four judges, Shrout and Fleiss (1979), table 2.
JUDGES = [[9, 2, 5, 8], [6, 1, 3, 2], [8, 4, 6, 8], [7, 1, 2, 6], [10, 5, 6, 9], [6, 2, 4, 7]]

# Six fictitious studies, Borenstein et al. (2009), chapter 14: standardized mean
# differences and their variances, worked out with the formulas of the book from the
# means, deviations and sizes it prints. The book shows them with four decimals, which
# is not enough to reach its results.
STUDY_EFFECT = [0.09452437, 0.27735640, 0.36654635, 0.66438510, 0.46180798, 0.18516464]
STUDY_VARIANCE = [0.03294729, 0.03070488, 0.04987975, 0.01051408, 0.04266460, 0.02342033]

# Admissions to Berkeley in 1973, Bickel et al. (1975): one table per department,
# [[men admitted, women admitted], [men rejected, women rejected]].
BERKELEY = [
    [[512, 89], [313, 19]], [[353, 17], [207, 8]], [[120, 202], [205, 391]],
    [[138, 131], [279, 244]], [[53, 94], [138, 299]], [[22, 24], [351, 317]],
]

# The 15 p-values of Benjamini and Hochberg (1995), section 3.2.
FIFTEEN_P = [
    0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344, 0.0459, 0.3240,
    0.4262, 0.5719, 0.6528, 0.7590, 1.000,
]

# Bodily injury claims in five states over twelve quarters, Hachemeister (1975).
STATE_RATIO = [
    [1738, 1642, 1794, 2051, 2079, 2234, 2032, 2035, 2115, 2262, 2267, 2517],
    [1364, 1408, 1597, 1444, 1342, 1675, 1470, 1448, 1464, 1831, 1612, 1471],
    [1759, 1685, 1479, 1763, 1674, 2103, 1502, 1622, 1828, 2155, 2233, 2059],
    [1223, 1146, 1010, 1257, 1426, 1532, 1953, 1123, 1343, 1243, 1762, 1306],
    [1456, 1499, 1609, 1741, 1482, 1572, 1606, 1735, 1607, 1573, 1613, 1690],
]
STATE_WEIGHT = [
    [7861, 9251, 8706, 8575, 7917, 8263, 9456, 8003, 7365, 7832, 7849, 9077],
    [1622, 1742, 1523, 1515, 1622, 1602, 1964, 1515, 1527, 1748, 1654, 1861],
    [1147, 1357, 1329, 1204, 998, 1077, 1277, 1218, 896, 1003, 1108, 1121],
    [407, 396, 348, 341, 315, 328, 352, 331, 287, 384, 321, 342],
    [2902, 3172, 3046, 3068, 2693, 2910, 3275, 2697, 2663, 3017, 3242, 3425],
]

# Reinsurance Association of America, as printed in the ChainLadder package.
RAA = [
    [5012, 8269, 10907, 11805, 13539, 16181, 18009, 18608, 18662, 18834],
    [106, 4285, 5396, 10666, 13782, 15599, 15496, 16169, 16704],
    [3410, 8992, 13873, 16141, 18735, 22214, 22863, 23466],
    [5655, 11555, 15766, 21266, 23425, 26083, 27067],
    [1092, 9565, 15836, 22169, 25955, 26180],
    [1513, 6445, 11702, 12935, 15852],
    [557, 4020, 10946, 12314],
    [1351, 6947, 13112],
    [3133, 5395],
    [2063],
]

# Taylor and Ashe (1983), as printed in Mack (1993), table 1.
TAYLOR_ASHE = [
    [357848, 1124788, 1735330, 2218270, 2745596, 3319994, 3466336, 3606286, 3833515, 3901463],
    [352118, 1236139, 2170033, 3353322, 3799067, 4120063, 4647867, 4914039, 5339085],
    [290507, 1292306, 2218525, 3235179, 3985995, 4132918, 4628910, 4909315],
    [310608, 1418858, 2195047, 3757447, 4029929, 4381982, 4588268],
    [443160, 1136350, 2128333, 2897821, 3402672, 3873311],
    [396132, 1333217, 2180715, 2985752, 3691712],
    [440832, 1288463, 2419861, 3483130],
    [359480, 1421128, 2864498],
    [376686, 1363294],
    [344014],
]

# Merz and Wuthrich (2008), table 2, as printed in the ChainLadder package.
MERZ_WUTHRICH = [
    [2202584, 3210449, 3468122, 3545070, 3621627, 3644636, 3669012, 3674511, 3678633],
    [2350650, 3553023, 3783846, 3840067, 3865187, 3878744, 3898281, 3902425],
    [2321885, 3424190, 3700876, 3798198, 3854755, 3878993, 3898825],
    [2171487, 3165274, 3395841, 3466453, 3515703, 3548422],
    [2140328, 3157079, 3399262, 3500520, 3585812],
    [2290664, 3338197, 3550332, 3641036],
    [2148216, 3219775, 3428335],
    [2143728, 3158581],
    [2144738],
]


def square(rows):
    """A triangle as a square array, with nan in the cells still to come."""
    out = np.full((len(rows), len(rows)), np.nan)
    for i, row in enumerate(rows):
        out[i, : len(row)] = row
    return out


def _open(url):
    # Stata's site turns away the name that urllib gives by default
    request = urllib.request.Request(url, headers={"User-Agent": "dataset-download"})
    return urllib.request.urlopen(request, timeout=60)


def _download(name):
    url, fingerprint = DOWNLOADS[name]
    CACHE.mkdir(exist_ok=True)
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists():
        try:
            answer = _open(url)
        except urllib.error.HTTPError:  # CRAN moves old versions to its archive
            folder, file = url.rsplit("/", 1)
            package = file.split("_")[0]
            answer = _open(f"{folder}/Archive/{package}/{file}")
        with answer:
            path.write_bytes(answer.read())
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != fingerprint:
        raise RuntimeError(f"{url} is not the file this bank was built with")
    return raw


def petersen():
    """Columns firm, year, x and y of Petersen's test data (5,000 rows)."""
    return np.loadtxt(io.BytesIO(_download("petersen")))


def idle2():
    """Columns usr and idle of Stata's idle2 data (30 periods)."""
    import pandas as pd

    table = pd.read_stata(io.BytesIO(_download("idle2"))).sort_values("time")
    return table[["usr", "idle"]].to_numpy(float)


def _survey():
    import rdata

    path = CACHE / "schools.csv"
    if not path.exists():
        with tarfile.open(fileobj=io.BytesIO(gzip.decompress(_download("survey")))) as tar:
            raw = tar.extractfile("survey/data/api.rda").read()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tables = rdata.conversion.convert(rdata.parser.parse_data(raw))
        with open(path, "w", newline="", encoding="utf-8") as file:
            out = csv.writer(file)
            columns = ["stype", "stype", "api00", "enroll", "fpc"]
            for kind, *row in tables["apistrat"][columns].itertuples(index=False):
                out.writerow(["strata", kind, *row])
            columns[1] = "dnum"
            for kind, *row in tables["apiclus1"][columns].itertuples(index=False):
                out.writerow(["clusters", kind, *row])
            for kind, count in tables["apipop"]["stype"].value_counts().items():
                out.writerow(["state", kind, "", "", "", count])
    with open(path, encoding="utf-8") as file:
        return list(csv.reader(file))


def _schools(sample):
    """Type, stratum or district, score, students and size in the state, by column."""
    kind, label, score, students, size = zip(*(r[1:] for r in _survey() if r[0] == sample))
    return (
        np.array(kind), np.array(label), np.array(score, float), np.array(students, float),
        np.array(size, float).astype(int),
    )


def api_strata():
    """School scores, school type and number of schools of each type in California."""
    kind, _, score, _, size = _schools("strata")
    return score, kind, {str(k): int(v) for k, v in sorted(set(zip(kind, size)))}


def api_clusters():
    """School scores, school district and number of districts in California."""
    _, district, score, _, size = _schools("clusters")
    return score, district.astype(float).astype(int), int(size[0])


def api_post_strata(column="score"):
    """The same schools with their type, and the number of schools of each type in the state."""
    kind, district, score, students, size = _schools("clusters")
    state = {r[1]: int(r[5]) for r in _survey() if r[0] == "state"}
    y = score if column == "score" else students
    return y, district.astype(float).astype(int), kind, int(size[0]), dict(sorted(state.items()))
