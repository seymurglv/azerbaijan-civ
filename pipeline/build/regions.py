"""Azerbaijan's 14 economic regions (Presidential Decree of 7 July 2021) and the Rayons in each.

A Rayon is one of the 75 units the State Statistical Committee publishes figures for (Lənkəran, Şəki and Yevlax are
each one unit, city and rayon together; Şuşa city sits inside Şuşa rayon). Names are in Azerbaijani and match the
NAME_AZ of the committee's web map outlines (source ssc_rayons); `zone` is that map's "rayonZona" code for the
region, which the world builder checks every Rayon against.
"""

# (abbr, Azerbaijani name, English name, zone, [(rayon id, Azerbaijani name)])
REGIONS = [
    ("BA", "Bakı", "Baku", "001", [
        ("baki", "Bakı"),
    ]),
    ("AX", "Abşeron-Xızı", "Absheron-Khizi", "110", [
        ("sumqayit", "Sumqayıt"),
        ("abseron", "Abşeron"),
        ("xizi", "Xızı"),
    ]),
    ("DS", "Dağlıq Şirvan", "Mountainous Shirvan", "120", [
        ("samaxi", "Şamaxı"),
        ("ismayilli", "İsmayıllı"),
        ("agsu", "Ağsu"),
        ("qobustan", "Qobustan"),
    ]),
    ("GD", "Gəncə-Daşkəsən", "Ganja-Dashkasan", "130", [
        ("gence", "Gəncə"),
        ("naftalan", "Naftalan"),
        ("daskesen", "Daşkəsən"),
        ("goygol", "Göygöl"),
        ("samux", "Samux"),
        ("goranboy", "Goranboy"),
    ]),
    ("QR", "Qarabağ", "Karabakh", "140", [
        ("xankendi", "Xankəndi"),
        ("agcabedi", "Ağcabədi"),
        ("agdam", "Ağdam"),
        ("agdere", "Ağdərə"),
        ("berde", "Bərdə"),
        ("fuzuli", "Füzuli"),
        ("xocali", "Xocalı"),
        ("xocavend", "Xocavənd"),
        ("susa", "Şuşa"),
        ("terter", "Tərtər"),
    ]),
    ("QT", "Qazax-Tovuz", "Gazakh-Tovuz", "150", [
        ("agstafa", "Ağstafa"),
        ("gedebey", "Gədəbəy"),
        ("qazax", "Qazax"),
        ("semkir", "Şəmkir"),
        ("tovuz", "Tovuz"),
    ]),
    ("QX", "Quba-Xaçmaz", "Guba-Khachmaz", "160", [
        ("quba", "Quba"),
        ("qusar", "Qusar"),
        ("xacmaz", "Xaçmaz"),
        ("sabran", "Şabran"),
        ("siyezen", "Siyəzən"),
    ]),
    ("LA", "Lənkəran-Astara", "Lankaran-Astara", "170", [
        ("lenkeran", "Lənkəran"),
        ("astara", "Astara"),
        ("celilabad", "Cəlilabad"),
        ("lerik", "Lerik"),
        ("masalli", "Masallı"),
        ("yardimli", "Yardımlı"),
    ]),
    ("MA", "Mərkəzi Aran", "Central Aran", "180", [
        ("mingecevir", "Mingəçevir"),
        ("yevlax", "Yevlax"),
        ("agdas", "Ağdaş"),
        ("goycay", "Göyçay"),
        ("kurdemir", "Kürdəmir"),
        ("ucar", "Ucar"),
        ("zerdab", "Zərdab"),
    ]),
    ("MM", "Mil-Muğan", "Mil-Mughan", "190", [
        ("beyleqan", "Beyləqan"),
        ("imisli", "İmişli"),
        ("saatli", "Saatlı"),
        ("sabirabad", "Sabirabad"),
    ]),
    ("SZ", "Şəki-Zaqatala", "Shaki-Zagatala", "210", [
        ("seki", "Şəki"),
        ("balaken", "Balakən"),
        ("qebele", "Qəbələ"),
        ("qax", "Qax"),
        ("oguz", "Oğuz"),
        ("zaqatala", "Zaqatala"),
    ]),
    ("EZ", "Şərqi Zəngəzur", "East Zangezur", "220", [
        ("cebrayil", "Cəbrayıl"),
        ("kelbecer", "Kəlbəcər"),
        ("qubadli", "Qubadlı"),
        ("lacin", "Laçın"),
        ("zengilan", "Zəngilan"),
    ]),
    ("NX", "Naxçıvan", "Nakhchivan", "100", [
        ("naxcivan", "Naxçıvan"),
        ("babek", "Babək"),
        ("culfa", "Culfa"),
        ("kengerli", "Kəngərli"),
        ("ordubad", "Ordubad"),
        ("sederek", "Sədərək"),
        ("sahbuz", "Şahbuz"),
        ("serur", "Şərur"),
    ]),
    ("SS", "Şirvan-Salyan", "Shirvan-Salyan", "230", [
        ("sirvan", "Şirvan"),
        ("bilesuvar", "Biləsuvar"),
        ("haciqabul", "Hacıqabul"),
        ("neftcala", "Neftçala"),
        ("salyan", "Salyan"),
    ]),
]

CAPITAL = "baki"

# State Statistical Committee English labels (stripped) → Rayon id.
SSC_NAMES = {
    "Baku city - total": "baki",
    "Nakhchivan city": "naxcivan", "Babak district": "babek", "Julfa district": "culfa", "Kangarli district": "kengerli",
    "Ordubad district": "ordubad", "Sadarak district": "sederek", "Shahbuz district": "sahbuz", "Sharur district": "serur",
    "Sumgayit city": "sumqayit", "Absheron district": "abseron", "Khizi district": "xizi",
    "Aghsu district": "agsu", "Ismayilli district": "ismayilli", "Gobustan district": "qobustan", "Shamakhi district": "samaxi",
    "Ganja city": "gence", "Naftalan city": "naftalan", "Dashkasan district": "daskesen", "Goranboy district": "goranboy",
    "Goygol district": "goygol", "Samukh district": "samux",
    "Khankendi city": "xankendi", "Aghjabadi district": "agcabedi", "Aghdam district": "agdam", "Aghdara district": "agdere",
    "Barda district": "berde", "Fuzuli district": "fuzuli", "Khojaly district": "xocali", "Khojavend district": "xocavend",
    "Shusha district": "susa", "Tartar district": "terter",
    "Aghstafa district": "agstafa", "Gadabay district": "gedebey", "Gazakh district": "qazax", "Shamkir district": "semkir",
    "Tovuz district": "tovuz",
    "Khachmaz district": "xacmaz", "Guba district": "quba", "Gusar district": "qusar", "Siyazan district": "siyezen",
    "Shabran district": "sabran",
    "Astara district": "astara", "Jalilabad district": "celilabad", "Lerik district": "lerik", "Lankaran district": "lenkeran",
    "Masalli district": "masalli", "Yardimli district": "yardimli",
    "Mingachevir city": "mingecevir", "Aghdash district": "agdas", "Goychay district": "goycay", "Kurdamir district": "kurdemir",
    "Ujar district": "ucar", "Yevlakh district": "yevlax", "Zardab district": "zerdab",
    "Beylagan district": "beyleqan", "Imishli district": "imisli", "Saatli district": "saatli", "Sabirabad district": "sabirabad",
    "Balakan district": "balaken", "Gakh district": "qax", "Gabala district": "qebele", "Oghuz district": "oguz",
    "Shaki district": "seki", "Zagatala district": "zaqatala",
    "Jabrayil district": "cebrayil", "Kalbajar district": "kelbecer", "Gubadli district": "qubadli", "Lachin district": "lacin",
    "Zangilan district": "zengilan",
    "Shirvan city": "sirvan", "Bilasuvar district": "bilesuvar", "Hajigabul district": "haciqabul",
    "Neftchala district": "neftcala", "Salyan district": "salyan",
}

# Town (Azerbaijani name) that is each Rayon's administrative centre, where it differs from the Rayon's name.
CENTRES = {"abseron": "Xırdalan", "kengerli": "Qıvraq", "sederek": "Heydərabad"}
