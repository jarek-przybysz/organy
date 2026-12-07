"""Silnik gry Bardzo Ostry Dyżur (Organ ATTACK!)
Pełna oficjalna talia z WorkshopUpload (Standard + rozszerzenie Ready Player 6):
- 24 karty Organów (23 standardowe + 1 Dziki Organ)
- 102 karty Akcji i Ataku (84 unikalne wzory z indywidualnymi grafikami w static/cards/)

Czysty Python, bez zewnętrznych zależności. Wszystkie mutacje odbywają się pod blokadą Room w server.py.
"""
import itertools
import random
import time

# ---------------------------------------------------------------- 24 organy
ORGANS = [
    # key, nazwa PL, nazwa EN (na karcie), emoji, kolor, plik obrazu
    ("appendix", "Wyrostek robaczkowy", "Appendix", "❓", "#8f9fb8", "/cards/organ_appendix.jpg"),
    ("bladder", "Pęcherz moczowy", "Bladder", "💧", "#e09b2d", "/cards/organ_bladder.jpg"),
    ("bones", "Kości", "Bones", "🦴", "#c8cf32", "/cards/organ_bones.jpg"),
    ("bowels", "Jelita", "Bowels", "🌀", "#7c6549", "/cards/organ_bowels.jpg"),
    ("brain", "Mózg", "Brain", "🧠", "#838788", "/cards/organ_brain.jpg"),
    ("esophagus", "Przełyk", "Esophagus", "🚇", "#16849b", "/cards/organ_esophagus.jpg"),
    ("eyes", "Oczy", "Eyes", "👀", "#28589c", "/cards/organ_eyes.jpg"),
    ("gallbladder", "Pęcherzyk żółciowy", "Gallbladder", "🪨", "#5a7038", "/cards/organ_gallbladder.jpg"),
    ("heart", "Serce", "Heart", "🫀", "#d64545", "/cards/organ_heart.jpg"),
    ("kidneys", "Nerki", "Kidneys", "🫘", "#8e3129", "/cards/organ_kidneys.jpg"),
    ("liver", "Wątroba", "Liver", "🍷", "#6b4735", "/cards/organ_liver.jpg"),
    ("lungs", "Płuca", "Lungs", "🫁", "#9b3154", "/cards/organ_lungs.jpg"),
    ("nose", "Nos", "Nose", "👃", "#b5b25c", "/cards/organ_nose.jpg"),
    ("pancreas", "Trzustka", "Pancreas", "🍬", "#5c8c3e", "/cards/organ_pancreas.jpg"),
    ("muscles", "Mięśnie szkieletowe", "Skeletal Muscles", "💪", "#b3446c", "/cards/organ_skeletal_muscles.jpg"),
    ("skin", "Skóra", "Skin", "🩹", "#c46233", "/cards/organ_skin.jpg"),
    ("spleen", "Śledziona", "Spleen", "🛡️", "#5c5349", "/cards/organ_spleen.jpg"),
    ("stomach", "Żołądek", "Stomach", "🍽️", "#459e56", "/cards/organ_stomach.jpg"),
    ("teeth", "Zęby", "Teeth", "🦷", "#823835", "/cards/organ_teeth.jpg"),
    ("thyroid", "Tarczyca", "Thyroid", "🦋", "#5d3b75", "/cards/organ_thyroid.jpg"),
    ("tongue", "Język", "Tongue", "👅", "#1a85b8", "/cards/organ_tongue.jpg"),
    ("tonsils", "Migdałki", "Tonsils", "🗣️", "#e03e6d", "/cards/organ_tonsils.jpg"),
    ("trachea", "Tchawica", "Trachea", "🌬️", "#5c5f58", "/cards/organ_trachea.jpg"),
]
WILD_ORGAN = ("wild", "Dziki Organ", "Organ Wild", "🃏", "#23272a", "/cards/organ_wild.jpg")

ORGAN_INFO = {
    o[0]: {"key": o[0], "name": o[1], "en": o[2], "emoji": o[3], "color": o[4], "img": o[5]}
    for o in ORGANS + [WILD_ORGAN]
}

# ---------------------------------------------------------------- 55 kart Schorzeń (Afflictions)
# (slug pliku, tytuł EN, nazwa PL, atakuje [klucze], usuwa natychmiast [klucze], opis humorystyczny)
AFFLICTIONS = [
    ("acne", "Acne!", "Trądzik!", ["skin"], [], "Zatkany por akurat przed ważnym wyjściem!"),
    ("appendicitis", "Appendicitis!", "Zapalenie wyrostka!", ["appendix"], [], "Bolesne zapalenie wyrostka robaczkowego."),
    ("arrhythmia", "Arrhythmia!", "Arytmia!", ["heart"], [], "Serce gra własny jazz-metalowy rytm."),
    ("asthma", "Asthma!", "Astma!", ["lungs", "trachea"], [], "Skurcz oskrzeli — nie zapomnij inhalatora!"),
    ("biliary_dyskinesia", "Biliary Dyskinesia!", "Dyskineza dróg żółciowych!", ["gallbladder"], [], "Żółć nie płynie tak, jak powinna."),
    ("calcium_stones", "Calcium Stones!", "Kamienie wapniowe!", ["kidneys", "bladder"], [], "Odkładający się wapń tworzy bolesne kamienie."),
    ("cavity", "Cavity!", "Próchnica!", ["teeth"], [], "Mniej cukru! Szykuje się koronka u dentysty."),
    ("chronic_strep_throat", "Chronic Strep Throat!", "Przewlekła angina!", ["tonsils"], [], "Zbyt wiele infekcji dla bliźniaków-migdałków."),
    ("cirrhosis", "Cirrhosis!", "Marskość wątroby!", ["liver"], [], "Zbliznowacenie wątroby po ciężkich przejściach."),
    ("congestion", "Congestion!", "Zatkany nos!", ["nose"], [], "Całkowita blokada dróg nosowych."),
    ("conjunctivitis", "Conjunctivitis!", "Zapalenie spojówek!", ["eyes"], [], "Swędzi jak szalone i bardzo zaraża!"),
    ("crohns", "Crohn's!", "Choroba Crohna!", ["bowels"], [], "Zapalna choroba jelit daje o sobie znać."),
    ("cystic_fibrosis", "Cystic Fibrosis!", "Mukowiscydoza!", ["lungs", "pancreas"], [], "Uderza jednocześnie w oddychanie i trawienie."),
    ("day_old_burrito", "Day old Burrito!", "Wczorajsze burrito!", ["bowels", "stomach"], [], "Budka z jedzeniem w zaułku gwarantuje dwa dni w łazience."),
    ("diabetes", "Diabetes!", "Cukrzyca typu 1!", ["pancreas"], [], "Trzustka przestała produkować insulinę... prawda?"),
    ("enamel_erosion", "Enamel Erosion!", "Erozja szkliwa!", ["teeth"], [], "Kwaśne napoje ścierają szkliwo zębów."),
    ("esophageal_stricture", "Esophageal Stricture!", "Zwężenie przełyku!", ["esophagus"], [], "Bolesne zwężenie przełyku po przewlekłym refluksie."),
    ("fatty_liver", "Fatty Liver!", "Stłuszczenie wątroby!", ["liver"], [], "Wątroba nabiera niebezpiecznej masy."),
    ("foreign_object_in_eye", "Foreign Object in Eye!", "Ciało obce w oku!", ["eyes"], [], "Rzęsa czy paproch? Powodzenia, gruczole łzowy!"),
    ("fracture", "Fracture!", "Złamanie kości!", ["bones"], [], "Trzask! Złamana kość woła o gips."),
    ("gallstones", "Gallstones!", "Kamienie żółciowe!", ["gallbladder"], [], "Pęcherzyk żółciowy sam ulepił sobie kamyki."),
    ("glaucoma", "Glaucoma!", "Jaskra!", ["eyes"], [], "Rosnące ciśnienie w oku grozi utratą wzroku."),
    ("heart_attack", "Heart Attack!", "Zawał serca!", ["heart"], [], "Przepływ krwi zablokowany — natychmiast wezwij pomoc!"),
    ("heartburn", "Heartburn!", "Zgaga!", ["esophagus"], [], "Kwaśny refluks z żołądka pali przełyk żywym ogniem."),
    ("hepatosplenomegaly", "Hepatosplenomegaly!", "Hepatosplenomegalia!", ["spleen", "liver"], [], "Jednoczesne powiększenie wątroby i śledziony."),
    ("hypersplenism", "Hypersplenism!", "Hipersplenizm!", ["spleen"], [], "Nadaktywna śledziona filtruje krwinki zbyt gorliwie."),
    ("hyperthyroidism", "Hyperthyroidism!", "Nadczynność tarczycy!", ["thyroid"], [], "Król Tarczyca słynie z legendarnej nadprodukcji!"),
    ("hypothyroidism", "Hypothyroidism!", "Niedoczynność tarczycy!", ["thyroid"], [], "Spadek hormonów spowalnia cały metabolizm."),
    ("ibs_d", "IBS-d!", "Zespół jelita drażliwego!", ["bowels"], [], "Jelita w trybie alarmowym — biegiem!"),
    ("inflamed_taste_bud", "Inflamed Taste Bud!", "Zapalenie kubka smakowego!", ["tongue"], [], "Mały bąbelek na języku, a boli jak wielka katastrofa."),
    ("kidney_donor", "Kidney Donor!", "Dawca nerki!", ["kidneys"], [], "Spokojnie, przecież masz zapasową nerkę!"),
    ("lacerated_spleen", "Lacerated Spleen!", "Pęknięta śledziona!", ["spleen"], [], "Uraz ze sportów kontaktowych wymaga hospitalizacji."),
    ("love", "Love!", "Miłość!", ["heart", "stomach"], ["brain"], "Motyle w brzuchu atakują Serce lub Żołądek — albo całkowicie USUWAJĄ Mózg!"),
    ("mental_illness", "Mental Illness!", "Choroba psychiczna!", ["brain"], [], "Zaburzenia równowagi chemicznej uderzają w procesy myślowe."),
    ("muscle_contusion", "Muscle Contusion!", "Stłuczenie mięśnia!", ["muscles", "skin"], [], "Siniak. Po prostu wielki, bolesny siniak."),
    ("muscular_dystrophy", "Muscular Dystrophy!", "Dystrofia mięśniowa!", ["muscles"], [], "Postępujące osłabienie mięśni szkieletowych."),
    ("nosebleed", "Nosebleed!", "Krwotok z nosa!", ["nose"], [], "Suche powietrze albo uraz — dywan już tego nie zapomni."),
    ("osteoporosis", "Osteoporosis!", "Osteoporoza!", ["bones"], [], "Kości stają się kruche i delikatne."),
    ("overactive_bladder", "Overactive Bladder!", "Nadaktywny pęcherz!", ["bladder"], [], "Musisz do toalety. Nawet wtedy, gdy wcale nie musisz."),
    ("pancreatitis", "Pancreatitis!", "Zapalenie trzustki!", ["pancreas"], ["gallbladder"], "Atakuje Trzustkę lub natychmiast USUWA Pęcherzyk żółciowy!"),
    ("psoriasis", "Psoriasis!", "Łuszczyca!", ["skin"], [], "Suche, swędzące zmiany na skórze."),
    ("ruptured_appendix", "Ruptured Appendix!", "Pęknięty wyrostek!", [], ["appendix"], "Natychmiast USUWA Wyrostek robaczkowy (2 schorzenia na Dzikim Organie)!"),
    ("scalding_coffee", "Scalding Coffee!", "Wrząca kawa!", ["tongue"], [], "Język poparzony przez zaufanego przyjaciela z kubka."),
    ("stomach_ulcer", "Stomach Ulcer!", "Wrzód żołądka!", ["stomach"], [], "Bolesna nadżerka w błonie śluzowej żołądka."),
    ("stroke", "Stroke!", "Udar mózgu!", ["brain"], [], "Skrzep blokuje dopływ krwi do mózgu."),
    ("tendonitis", "Tendonitis!", "Zapalenie ścięgien!", ["muscles", "bones"], [], "Zapalenie ścięgien łączących mięśnie z kośćmi. Auć!"),
    ("thyroiditis", "Thyroiditis!", "Zapalenie tarczycy!", ["thyroid"], [], "Układ odpornościowy buntuje się przeciwko tarczycy."),
    ("tonsil_stones", "Tonsil Stones!", "Kamienie migdałkowe!", ["tonsils"], [], "Złogi wapnia na migdałkach — obrzydliwe, ale skuteczne."),
    ("tonsillitis", "Tonsillitis!", "Zapalenie migdałków!", ["tonsils"], [], "Bolesny stan zapalny migdałków."),
    ("total_colectomy", "Total Colectomy!", "Kolektomia całkowita!", ["bowels"], ["appendix"], "Atakuje Jelita lub przy okazji całkowicie USUWA Wyrostek robaczkowy!"),
    ("tracheal_stenosis", "Tracheal Stenosis!", "Zwężenie tchawicy!", ["trachea"], [], "Zwężenie tchawicy utrudnia łapanie oddechu."),
    ("upper_respiratory_infection", "Upper Respiratory Infection!", "Infekcja górnych dróg oddechowych!", ["nose", "lungs", "trachea"], [], "Wirus atakujący nos, tchawicę lub płuca."),
    ("urinary_tract_infection", "Urinary Tract Infection!", "Zakażenie układu moczowego!", ["bladder", "kidneys"], [], "Bolesne ZUM uderza w pęcherz moczowy lub nerki."),
    ("vomit", "Vomit!", "Wymioty!", ["stomach", "esophagus", "tongue", "teeth"], [], "Wzburzony żołądek atakuje Żołądek, Przełyk, Język lub Zęby!"),
    ("walking_pneumonia", "Walking Pneumonia!", "Chodzone zapalenie płuc!", ["lungs", "trachea"], [], "Bakteryjna infekcja wędrująca z tchawicy prosto do płuc."),
]

# 9 unikalnych kart Dzikiej Choroby (Affliction Wild W - po 1 szt. każda)
NAMED_WILDS = [
    ("benign_tumor", "Benign Tumor!", "Łagodny Guz!", "Wygląda dziwnie — zagraj jako Schorzenie na dowolny organ."),
    ("botched_surgery", "Botched Surgery!", "Spartaczona Operacja!", "Ups, zła karta pacjenta! Zagraj jako Schorzenie na dowolny organ."),
    ("cancer", "Cancer!", "Nowotwór!", "Nieprawidłowy rozrost komórek — zagraj jako Schorzenie na dowolny organ."),
    ("hemorrhage", "Hemorrhage!", "Krwotok!", "Krwawienie nie brzmi dobrze — zagraj jako Schorzenie na dowolny organ."),
    ("hypochondria", "Hypochondria!", "Hipochondria!", "Za dużo diagnoz z Internetu! Zagraj jako Schorzenie na dowolny organ."),
    ("infection", "Infection!", "Infekcja!", "Inwazja wirusów lub bakterii — zagraj jako Schorzenie na dowolny organ."),
    ("malpractice", "Malpractice!", "Błąd Lekarski!", "Zegarek chirurga został w brzuchu! Zagraj jako Schorzenie na dowolny organ."),
    ("multiple_sclerosis", "Multiple Sclerosis!", "Stwardnienie Rozsiane!", "Choroba układu nerwowego — zagraj jako Schorzenie na dowolny organ."),
    ("neglect", "Neglect!", "Zaniedbanie!", "Czekanie z wizytą na ostatnią chwilę — zagraj jako Schorzenie na dowolny organ."),
]

COLD_TEXT = (
    "TAKTYCZNA: Przekaż Przeziębienie przeciwnikowi i zabierz mu losową kartę z ręki. "
    "Tej karty NIE można odrzucić przy wymianie! Jeśli zostanie zablokowana, wraca na Twoją rękę."
)

# Pozostałe 20 wzorów kart specjalnych (łącznie 38 kart)
# (slug, tytuł EN, nazwa PL, kind, liczba szt., kategoria, instant, unblockable, once, opis PL)
SPECIALS = [
    ("outbreak", "Outbreak!", "Epidemia!", "outbreak", 3, "wild", True, False, False,
     "DZIKA + NATYCHMIASTOWA 🔥: Zagraj w dowolnej chwili jako Schorzenie na dowolny organ przeciwnika! Nie zużywa tury (dobierasz kartę)."),
    ("necrosis", "Necrosis!", "Martwica!", "necrosis", 4, "wild", False, False, False,
     "Śmierć organu! Natychmiast usuwa wybrany organ przeciwnika (na Dzikim Organie liczy się jako 2 schorzenia)."),
    ("metastasis", "Metastasis!", "Przerzuty!", "metastasis", 2, "instant", True, False, False,
     "NATYCHMIASTOWA 🔥: Tuż po udanym ataku Schorzeniem lub Dziką Chorobą zaatakuj inny organ tego samego przeciwnika (dobierasz kartę)."),
    ("contagious", "Contagious!", "Zaraźliwy!", "contagious", 3, "tactical", True, False, False,
     "NATYCHMIASTOWA 🔥: Gdy Twój organ zostanie zaatakowany, natychmiast odpowiedz Dziką Chorobą na organ dowolnego przeciwnika!"),
    ("immunity_boost", "Immunity Boost!", "Wzmocnienie Odporności!", "immunity", 5, "instant", True, False, False,
     "NATYCHMIASTOWA 🔥: Zablokuj zagrywaną kartę przeciwnika w dowolnym momencie (obie karty są odrzucane, dobierasz kartę)."),
    ("vaccine", "Vaccine!", "Szczepionka!", "vaccine", 3, "resistance", False, False, False,
     "ODPORNOŚĆ: Przez 2 tury jesteś niewrażliwy na karty Schorzeń (Affliction), Dzikie (Wild) oraz Martwicę (Necrosis). Nie chroni przed Zaraźliwym ani kartami taktycznymi."),
    ("cryopreservation", "Cryopreservation!", "Kriokonserwacja!", "cryo", 1, "resistance", True, False, False,
     "NATYCHMIASTOWA 🔥: Przez 2 swoje tury nie możesz zagrywać kart, ale jesteś niewrażliwy na KAŻDY ruch przeciwników (nawet Przeszczep i Zaraźliwego)!"),
    ("medicine", "Medicine!", "Lekarstwo!", "medicine", 2, "cure", False, False, False,
     "LECZENIE: Usuń 1 wybrane schorzenie z własnego organu. Liczy się jako tura."),
    ("medical_miracle", "Medical Miracle!", "Cud Medycyny!", "miracle", 1, "cure", False, False, False,
     "LECZENIE: Usuń do 2 schorzeń ze swoich własnych organów. Liczy się jako tura."),
    ("common_cold", "Common Cold!", "Przeziębienie!", "cold", 1, "tactical", False, False, False, COLD_TEXT),
    ("sedate", "Sedate!", "Uśpienie!", "sedate", 2, "tactical", False, False, False,
     "TAKTYCZNA: Wybrany przeciwnik wypada z gry na 2 tury — nie może wykonywać ruchów ANI się bronić!"),
    ("narcolepsy", "Narcolepsy!", "Narkolepsja!", "narcolepsy", 2, "tactical", True, False, False,
     "NATYCHMIASTOWA 🔥: Nagły atak snu! Wybrany przeciwnik nie może wykonać żadnego ruchu ani obrony przez najbliższą kolejkę."),
    ("situs_inversus", "Situs Inversus!", "Odwrócenie Trzewi!", "reverse", 1, "tactical", True, False, False,
     "NATYCHMIASTOWA 🔥: Odwraca kierunek rozgrywki wokół stołu! Nie zużywa tury (dobierasz kartę)."),
    ("transplant", "Transplant!", "Przeszczep!", "transplant", 1, "tactical", False, False, True,
     "TAKTYCZNA (1× na grę!): Zabierasz wybrany organ od przeciwnika wraz z jego schorzeniami (nie oddajesz swojego organu!)."),
    ("its_alive", "It's Alive!", "To Żyje!", "itsalive", 1, "tactical", False, False, True,
     "TAKTYCZNA (1× na grę!): Zabierz dla siebie dowolny usunięty wcześniej organ ze stosu odrzuconych organów (poza Dzikim Organem)."),
    ("by_the_book", "By the Book!", "Zgodnie z Przepisami!", "bythebook", 1, "bureaucracy", False, True, False,
     "BIUROKRACJA (nie do zablokowania!): Wszyscy gracze odrzucają z ręki wszystkie karty inne niż zwykłe Schorzenia (w tym Dzikie)."),
    ("chart_mix_up", "Chart Mix-up", "Pomylone Karty!", "chartmixup", 1, "bureaucracy", False, True, False,
     "BIUROKRACJA (nie do zablokowania!): Gracze odrzucają ręce na stos odrzuconych; tasujemy stos odrzuconych i rozdajemy z niego po 5 kart (reszta stosu odrzuconych zostaje!)."),
    ("clinical_audit", "Clinical Audit!", "Kontrola Kliniczna!", "audit", 1, "bureaucracy", True, True, False,
     "BIUROKRACJA + NATYCHMIASTOWA 🔥 (nie do zablokowania!): Przeciwnicy pokazują ręce, a Ty odrzucasz po 1 wybranej karcie od każdego."),
    ("research", "Research!", "Badania!", "research", 2, "bureaucracy", False, True, False,
     "BIUROKRACJA (nie do zablokowania!): Przejrzyj stos kart odrzuconych i wymień tę kartę na dowolną wybraną kartę ze stosu."),
    ("poisoned", "POISONED!", "Zatrucie!", "poison", 1, "poison", True, True, False,
     "PUŁAPKA (nie do zablokowania!): Gdy dobierzesz tę kartę na rękę, musisz natychmiast usunąć jeden ze swoich WŁASNYCH organów."),
]

WILD_KINDS = {"wild", "necrosis", "metastasis", "outbreak", "contagious"}
ATTACK_KINDS = {"affliction", "wild", "necrosis", "metastasis", "outbreak", "contagious"}
VACCINE_BLOCKED_KINDS = {"affliction", "wild", "necrosis", "metastasis", "outbreak"}

REACTION_SECONDS = 5
PROMPT_SECONDS = 14
POISON_SECONDS = 30
AUDIT_SECONDS = 35
RESEARCH_SECONDS = 30

PRESETS = {
    "normal": {"mode": "normal", "need": 2, "wild_need": 4, "use_wilds": True,
               "play_all": False, "redraw_empty": False},
    "advanced": {"mode": "advanced", "need": 3, "wild_need": 5, "use_wilds": False,
                 "play_all": True, "redraw_empty": True},
}

_uid = itertools.count(1)


def nid(prefix):
    return f"{prefix}{next(_uid)}"


def build_attack_deck(use_wilds=True):
    deck = []
    for slug, en, name, aff, rem, flav in AFFLICTIONS:
        parts = []
        if aff:
            parts.append("Atakuje: " + " lub ".join(ORGAN_INFO[a]["name"] for a in aff))
        if rem:
            parts.append("USUŃ: " + " / ".join(ORGAN_INFO[r]["name"] for r in rem))
        txt = ". ".join(parts) + "."
        deck.append({
            "uid": nid("c"), "slug": slug, "img": f"/cards/{slug}.jpg",
            "kind": "affliction", "cat": "affliction",
            "name": name, "en": en,
            "targets": list(aff), "removes": list(rem),
            "instant": False, "unblockable": False, "once": False,
            "text": txt, "flavor": flav,
        })
    if use_wilds:
        for slug, en, name, flav in NAMED_WILDS:
            deck.append({
                "uid": nid("c"), "slug": slug, "img": f"/cards/{slug}.jpg",
                "kind": "wild", "cat": "wild",
                "name": name, "en": en,
                "targets": [], "removes": [],
                "instant": False, "unblockable": False, "once": False,
                "text": "DZIKA CHOROBA: Zagraj jako Schorzenie na dowolny organ przeciwnika (1 obrażenie).",
                "flavor": flav,
            })
    for slug, en, name, kind, count, cat, instant, unblockable, once, text in SPECIALS:
        if not use_wilds and kind in WILD_KINDS:
            continue
        for _ in range(count):
            deck.append({
                "uid": nid("c"), "slug": slug, "img": f"/cards/{slug}.jpg",
                "kind": kind, "cat": cat,
                "name": name, "en": en,
                "targets": [], "removes": [],
                "instant": instant, "unblockable": unblockable, "once": once,
                "text": text, "flavor": "",
            })
    random.shuffle(deck)
    return deck


def card_catalog():
    """Zwraca pełny katalog kart do podglądu w zasadach/galerii."""
    organs = [ORGAN_INFO[k] for k in [o[0] for o in ORGANS] + ["wild"]]
    sample = build_attack_deck(use_wilds=True)
    by_slug = {}
    counts = {}
    for c in sample:
        counts[c["slug"]] = counts.get(c["slug"], 0) + 1
        if c["slug"] not in by_slug:
            by_slug[c["slug"]] = {
                "slug": c["slug"], "img": c["img"], "name": c["name"], "en": c["en"],
                "cat": c["cat"], "kind": c["kind"], "text": c["text"], "flavor": c["flavor"],
                "instant": c["instant"], "unblockable": c["unblockable"], "once": c["once"],
            }
    cards = []
    for slug, item in sorted(by_slug.items(), key=lambda kv: (kv[1]["cat"] != "affliction", kv[1]["cat"], kv[1]["name"])):
        d = dict(item, count=counts[slug])
        cards.append(d)
    return {"organs": organs, "cards": cards}


CATALOG_CACHE = card_catalog()


def reset_card(card):
    """Czyści tymczasowe pola karty przy trafieniu na stos odrzuconych."""
    if "weight" in card:
        card = dict(card)
        card.pop("weight", None)
    return card


class GameError(Exception):
    pass


# ======================================================================
class Game:
    def __init__(self, room_id):
        self.room_id = room_id
        self.players = []
        self.host = None
        self.phase = "lobby"
        self.options = dict(PRESETS["normal"])
        self.deck, self.discard, self.exile, self.organ_discard, self.organ_box = [], [], [], [], []
        self.turn = 0
        self.direction = 1
        self.log = []
        self.version = 0
        self.pending = None          # okno reakcji (Immunity Boost)
        self.prompt_queue = []       # kolejka okien reakcyjnych (Metastasis / Contagious)
        self.audit_prompt = None     # okno Kontroli Klinicznej
        self.research_prompt = None  # okno Badań (wybór karty z odrzuconych)
        self.poison_queue = []       # gracze usuwający organ przez Zatrucie
        self.turn_over = False
        self.moves_this_turn = 0
        self.winner = None
        self.last_event = None

    # ------------------------------------------------------------ pomocnicze
    @property
    def prompt(self):
        return self.prompt_queue[0] if self.prompt_queue else None

    def bump(self):
        self.version += 1

    def say(self, msg):
        self.log.append({"t": time.time(), "msg": msg})
        self.log = self.log[-80:]

    def P(self, pid):
        for p in self.players:
            if p["id"] == pid:
                return p
        raise GameError("Nieznany gracz")

    def alive(self):
        return [p for p in self.players if p["alive"]]

    def opponents(self, p, include_cryo=False):
        return [q for q in self.alive()
                if q["id"] != p["id"] and (include_cryo or q.get("cryo", 0) <= 0)]

    def current(self):
        return self.players[self.turn] if self.players else None

    def is_incapacitated(self, p):
        return not p["alive"] or p.get("sedated", 0) > 0 or p.get("cryo", 0) > 0 or p.get("mute_round", False)

    def find_organ(self, p, ouid):
        for o in p["organs"]:
            if o["uid"] == ouid:
                return o
        raise GameError("Ten organ już zniknął")

    def hand_card(self, p, cuid):
        for c in p["hand"]:
            if c["uid"] == cuid:
                return c
        raise GameError("Nie masz tej karty na ręce")

    def need_for(self, organ):
        return self.options["wild_need"] if organ["key"] == "wild" else self.options["need"]

    def aff_count(self, organ):
        return sum(c.get("weight", 1) for c in organ["afflictions"])

    def to_discard(self, card):
        self.discard.append(reset_card(card))

    def to_exile(self, card):
        self.exile.append(reset_card(card))

    def finish_card(self, card):
        if card.get("once"):
            self.to_exile(card)
        else:
            self.to_discard(card)

    def aff_matches_organ(self, aff, organ):
        if aff["kind"] in ("wild", "necrosis", "metastasis", "outbreak", "contagious"):
            return True
        if organ["key"] == "wild":
            return True
        return organ["key"] in aff.get("targets", []) or organ["key"] in aff.get("removes", [])

    # ------------------------------------------------------------ lobby
    def add_player(self, name):
        if self.phase != "lobby":
            raise GameError("Gra już się rozpoczęła")
        if len(self.players) >= 6:
            raise GameError("Pokój jest pełny (maks. 6 graczy)")
        name = (name or "Gracz").strip()[:16] or "Gracz"
        existing = {p["name"] for p in self.players}
        base, i = name, 2
        while name in existing:
            name = f"{base}{i}"
            i += 1
        p = {
            "id": nid("p"), "token": nid("t") + str(random.randint(10**8, 10**9)),
            "name": name, "organs": [], "hand": [], "alive": True,
            "sedated": 0, "cryo": 0, "mute_round": False,
            "vaccinated": 0, "vaccine_cards": [],
            "last_seen": time.time(),
        }
        self.players.append(p)
        if self.host is None:
            self.host = p["id"]
        self.say(f"{name} dołączył(a) do pokoju.")
        self.bump()
        return p

    def remove_player(self, pid):
        p = self.P(pid)
        if self.phase == "lobby":
            self.players.remove(p)
            if self.host == pid:
                self.host = self.players[0]["id"] if self.players else None
            self.say(f"{p['name']} opuścił(a) pokój.")
        else:
            p["left"] = True
            if p["alive"]:
                if self.research_prompt and self.research_prompt["actor"] == pid:
                    self.to_discard(self.research_prompt["card"])
                    self.research_prompt = None
                if self.audit_prompt and self.audit_prompt["actor"] == pid:
                    self.audit_prompt = None
                self.prompt_queue = [pr for pr in self.prompt_queue if pr["actor"] != pid]
                self.eliminate(p, reason="opuścił(a) grę")
                if self.current() and self.current()["id"] == pid and self.phase == "play":
                    if self.pending:
                        self.to_discard(self.pending["action"]["card"])
                        self.pending = None
                    self.turn_over = True
            if self.host == pid:
                others = [q for q in self.players if q["id"] != pid]
                self.host = others[0]["id"] if others else None
            self.progress()
        self.bump()

    def set_options(self, pid, opts):
        if pid != self.host:
            raise GameError("Tylko gospodarz może zmieniać zasady")
        if self.phase != "lobby":
            raise GameError("Gra już trwa")
        preset = opts.get("mode")
        if preset in PRESETS and opts.get("apply_preset"):
            self.options = dict(PRESETS[preset])
        else:
            o = self.options
            if preset in ("normal", "advanced", "custom"):
                o["mode"] = preset
            if "need" in opts:
                o["need"] = max(1, min(5, int(opts["need"])))
            if "wild_need" in opts:
                o["wild_need"] = max(1, min(8, int(opts["wild_need"])))
            for k in ("use_wilds", "play_all", "redraw_empty"):
                if k in opts:
                    o[k] = bool(opts[k])
        self.bump()

    def start(self, pid):
        if pid != self.host:
            raise GameError("Tylko gospodarz może rozpocząć grę")
        if len(self.players) < 2:
            raise GameError("Potrzeba co najmniej 2 graczy")
        if self.phase == "play":
            raise GameError("Gra już trwa")
        random.shuffle(self.players)
        for p in self.players:
            p.update(organs=[], hand=[], alive=True, sedated=0, cryo=0, mute_round=False, vaccinated=0, vaccine_cards=[])
        organs = [
            {"uid": nid("o"), "key": k, "afflictions": []}
            for k in list(ORGAN_INFO.keys())
        ]
        random.shuffle(organs)
        per_player = len(organs) // len(self.players)
        deal_count = per_player * len(self.players)
        for i in range(deal_count):
            self.players[i % len(self.players)]["organs"].append(organs[i])
        self.organ_box = organs[deal_count:]
        self.deck = build_attack_deck(self.options["use_wilds"])
        self.discard, self.exile, self.organ_discard = [], [], []
        # Rozdaj po 5 kart bez Zatrucia na ręce startowej
        poisons = [c for c in self.deck if c["kind"] == "poison"]
        self.deck = [c for c in self.deck if c["kind"] != "poison"]
        for p in self.players:
            p["hand"] = [self.deck.pop() for _ in range(5)]
        self.deck += poisons
        random.shuffle(self.deck)
        self.pending = self.audit_prompt = self.research_prompt = None
        self.prompt_queue = []
        self.poison_queue = []
        self.winner = None
        self.phase = "play"
        self.direction = 1
        self.turn_over = False
        self.moves_this_turn = 0
        wild_holder = next((i for i, p in enumerate(self.players)
                            if any(o["key"] == "wild" for o in p["organs"])), None)
        self.turn = wild_holder if wild_holder is not None else 0
        mode_pl = {"normal": "NORMALNA", "advanced": "ZAAWANSOWANA", "custom": "WŁASNA"}.get(self.options["mode"], "NORMALNA")
        who = self.players[self.turn]["name"]
        extra = f" (odłożono do pudełka: {len(self.organ_box)} org.)" if self.organ_box else ""
        if wild_holder is not None:
            self.say(f"=== Nowa gra ({mode_pl})! Po {per_player} organów{extra}. {who} ma Dziki Organ i zaczyna! ===")
        else:
            self.say(f"=== Nowa gra ({mode_pl})! Po {per_player} organów{extra}. {who} zaczyna! ===")
        self.begin_turn()
        self.bump()

    # ------------------------------------------------------------ talia
    def draw_one(self, p):
        if not self.deck:
            if not self.discard:
                return None
            self.deck = self.discard
            self.discard = []
            random.shuffle(self.deck)
            self.say("Stos dobierania został przetasowany ze stosu kart odrzuconych.")
        c = self.deck.pop()
        if c["kind"] == "poison":
            self.to_discard(c)
            self.say(f"☠️ {p['name']} dobrał(a) ZATRUCIE! Musi natychmiast usunąć jeden ze swoich organów.")
            if p["organs"]:
                self.poison_queue.append({"pid": p["id"], "deadline": time.time() + POISON_SECONDS})
            return self.draw_one(p)
        p["hand"].append(c)
        return c

    def refill(self, p, target=5):
        guard = 0
        while len(p["hand"]) < target and guard < 60:
            guard += 1
            if self.draw_one(p) is None:
                break

    # ------------------------------------------------------------ grywalność
    def organ_targets_for(self, p, card):
        """Lista (player_id, organ_uid), w które może trafić karta."""
        k = card["kind"]
        res = []
        if k in ("affliction", "wild", "necrosis", "outbreak"):
            for q in self.opponents(p):
                if q.get("vaccinated", 0) > 0:
                    continue
                for o in q["organs"]:
                    if k == "affliction" and not self.aff_matches_organ(card, o):
                        continue
                    res.append((q["id"], o["uid"]))
        elif k == "transplant":
            for q in self.opponents(p):
                for o in q["organs"]:
                    res.append((q["id"], o["uid"]))
        return res

    def revivable_organs(self):
        return [o for o in self.organ_discard if o["key"] != "wild"]

    def researchable_cards(self):
        return [c for c in self.discard if c["kind"] != "research"]

    def table_free(self):
        return (
            self.phase == "play"
            and not self.pending
            and not self.prompt_queue
            and not self.audit_prompt
            and not self.research_prompt
            and not self.poison_queue
        )

    def playable(self, p, card):
        """Czy gracz p może zagrać daną kartę w obecnym stanie (w swojej turze lub jako instant)."""
        if self.is_incapacitated(p):
            return False
        k = card["kind"]
        if k in ("immunity", "metastasis", "contagious", "poison"):
            return False  # wyłącznie reakcyjne / automatyczne
        is_my_turn = self.current() and self.current()["id"] == p["id"] and not self.turn_over
        if not is_my_turn and not card.get("instant"):
            return False
        if not self.table_free():
            return False
        if k in ("affliction", "wild", "necrosis", "outbreak", "transplant"):
            return bool(self.organ_targets_for(p, card))
        if k == "vaccine":
            return p.get("vaccinated", 0) <= 0
        if k in ("medicine", "miracle"):
            return any(o["afflictions"] for o in p["organs"])
        if k == "itsalive":
            return bool(self.revivable_organs())
        if k == "research":
            return bool(self.researchable_cards())
        if k in ("audit", "cold"):
            return any(q["hand"] for q in self.opponents(p))
        if k in ("sedate", "narcolepsy"):
            return bool(self.opponents(p))
        if k == "cryo":
            return True
        if k in ("reverse", "bythebook", "chartmixup"):
            return bool(self.opponents(p, include_cryo=True))
        return False

    def has_turn_playable(self, p):
        """Czy gracz ma obowiązkową kartę tury (karty Instant 🔥 można zachować na później wg instrukcji)."""
        if self.moves_this_turn >= 12:
            return False
        return any(
            not c.get("instant")
            and not (self.options["play_all"] and c["kind"] in ("cold", "research", "chartmixup"))
            and self.playable(p, c)
            for c in p["hand"]
        )

    def swappable_cards(self, p):
        """Karty możliwe do wymiany (Przeziębienia nie wolno odrzucić w żaden inny sposób)."""
        return [c for c in p["hand"] if c["kind"] != "cold"]

    # ------------------------------------------------------------ przebieg tury
    def tick_player_start_of_turn(self, p):
        if p.get("vaccinated", 0) > 0:
            p["vaccinated"] -= 1
            if p["vaccinated"] <= 0:
                for vc in p.get("vaccine_cards", []):
                    self.to_discard(vc)
                p["vaccine_cards"] = []
                self.say(f"💉 Szczepionka gracza {p['name']} przestała działać.")

    def hand_needs_redraw(self, p):
        if not self.options["redraw_empty"]:
            return len(p["hand"]) < 5
        # W trybie dobierania przy pustej ręce samo Przeziębienie (nieusuwalne) nie blokuje dobrania kart
        return not any(c["kind"] != "cold" for c in p["hand"])

    def begin_turn(self):
        p = self.current()
        self.moves_this_turn = 0
        self.turn_over = False
        p["mute_round"] = False
        if self.options["redraw_empty"] and self.hand_needs_redraw(p):
            self.refill(p)

    def end_turn_internal(self):
        p = self.current()
        if p["alive"]:
            if self.hand_needs_redraw(p):
                self.refill(p)
        self.turn_over = True

    def after_move(self, was_instant=False):
        self.check_all()
        if self.phase != "play":
            return
        p = self.current()
        if not p["alive"] or self.is_incapacitated(p):
            self.end_turn_internal()
            return
        if was_instant:
            # Karty Natychmiastowe 🔥 nie zużywają tury aktywnego gracza
            if self.options["redraw_empty"] and not p["hand"]:
                self.refill(p)
            return
        self.moves_this_turn += 1
        if self.options["play_all"] and p["hand"] and self.has_turn_playable(p):
            return
        self.end_turn_internal()

    def advance(self):
        n = len(self.players)
        i = self.turn
        for _ in range(n * 8):
            i = (i + self.direction) % n
            q = self.players[i]
            if not q["alive"]:
                continue
            self.tick_player_start_of_turn(q)
            q["mute_round"] = False
            if q.get("cryo", 0) > 0:
                q["cryo"] -= 1
                left = f" (pozostało: {q['cryo']})" if q["cryo"] else " (koniec kriokonserwacji)"
                self.say(f"🧊 {q['name']} jest w kriokonserwacji i pomija turę{left}.")
                continue
            if q.get("sedated", 0) > 0:
                q["sedated"] -= 1
                left = f" (pozostało: {q['sedated']})" if q["sedated"] else ""
                self.say(f"😴 {q['name']} śpi i traci tę turę{left}.")
                continue
            break
        self.turn = i
        self.begin_turn()
        self.say(f"— Tura gracza: {self.current()['name']} —")

    def progress(self):
        if self.phase != "play":
            return
        now = time.time()
        if self.pending:
            pend = self.pending
            watchers = self.reaction_watchers()
            if now >= pend["deadline"] or all(w in pend["passed"] for w in watchers):
                self.close_reaction()
            else:
                return
        if self.audit_prompt:
            if now >= self.audit_prompt["deadline"]:
                self.auto_finish_audit()
            else:
                return
        if self.research_prompt:
            if now >= self.research_prompt["deadline"]:
                self.auto_finish_research()
            else:
                return
        while self.prompt_queue:
            pr = self.prompt_queue[0]
            actor = self.P(pr["actor"])
            if not self._prompt_still_valid(pr, actor):
                was_inst = pr["was_instant"]
                self.prompt_queue.pop(0)
                if not self.prompt_queue:
                    self.after_move(was_instant=was_inst)
                self.bump()
                continue
            if now >= pr["deadline"]:
                was_inst = pr["was_instant"]
                self.prompt_queue.pop(0)
                if not self.prompt_queue:
                    self.after_move(was_instant=was_inst)
                self.bump()
                continue
            return
        while self.poison_queue:
            item = self.poison_queue[0]
            q = self.P(item["pid"])
            if not q["alive"] or not q["organs"]:
                self.poison_queue.pop(0)
                continue
            if now >= item["deadline"]:
                o = random.choice(q["organs"])
                self.remove_organ(q, o, "został usunięty przez Zatrucie (wybór automatyczny)")
                self.poison_queue.pop(0)
                self.check_all()
                self.bump()
                continue
            return
        if self.phase != "play":
            return
        if self.turn_over or not self.current()["alive"] or self.is_incapacitated(self.current()):
            self.advance()
            self.bump()

    def _prompt_still_valid(self, pr, actor):
        if self.is_incapacitated(actor):
            return False
        if pr["kind"] == "metastasis":
            if not any(c["kind"] == "metastasis" for c in actor["hand"]):
                return False
            t_opp = self.P(pr["target_pid"])
            if not t_opp["alive"] or t_opp.get("cryo", 0) > 0 or t_opp.get("vaccinated", 0) > 0:
                return False
            return any(o["uid"] != pr["exclude"] for o in t_opp["organs"])
        if pr["kind"] == "contagious":
            if not any(c["kind"] == "contagious" for c in actor["hand"]):
                return False
            return any(bool(opp["organs"]) for opp in self.opponents(actor))
        return False

    # ------------------------------------------------------------ organy
    def remove_organ(self, owner, organ, why):
        if organ not in owner["organs"]:
            return
        owner["organs"].remove(organ)
        for a in organ["afflictions"]:
            self.to_discard(a)
        organ["afflictions"] = []
        self.organ_discard.append(organ)
        self.say(f"💀 {ORGAN_INFO[organ['key']]['name']} ({owner['name']}) {why}!")
        self.last_event = {"type": "remove", "pid": owner["id"], "organ": organ["key"], "v": self.version + 1}

    def eliminate(self, p, reason="nie ma już żadnych organów"):
        if not p["alive"]:
            return
        p["alive"] = False
        p["sedated"] = 0
        p["cryo"] = 0
        p["vaccinated"] = 0
        for vc in p.get("vaccine_cards", []):
            self.to_discard(vc)
        p["vaccine_cards"] = []
        for o in list(p["organs"]):
            p["organs"].remove(o)
            for a in o["afflictions"]:
                self.to_discard(a)
            o["afflictions"] = []
            self.organ_discard.append(o)
        for c in p["hand"]:
            self.to_discard(c)
        p["hand"] = []
        self.say(f"⚰️ {p['name']} {reason} i ODPADA Z GRY!")

    def check_all(self):
        for p in self.players:
            if p["alive"] and not p["organs"]:
                self.eliminate(p)
        alive = self.alive()
        if self.phase == "play" and len(alive) <= 1:
            self.phase = "over"
            self.winner = alive[0]["id"] if alive else None
            if self.pending:
                self.to_discard(self.pending["action"]["card"])
                self.pending = None
            if self.research_prompt:
                self.to_discard(self.research_prompt["card"])
                self.research_prompt = None
            self.prompt_queue = []
            self.audit_prompt = None
            self.poison_queue = []
            if alive:
                self.say(f"🏆 {alive[0]['name']} WYGRYWA! Ostatni żywy pacjent na dyżurze.")

    # ------------------------------------------------------------ akcje
    def describe(self, act):
        p = self.P(act["actor"])
        c = act["card"]
        s = f"{p['name']} zagrywa: {c['name']}"
        if act.get("target_pid"):
            q = self.P(act["target_pid"])
            if act.get("target_organ"):
                try:
                    o = self.find_organ(q, act["target_organ"])
                    s += f" na {ORGAN_INFO[o['key']]['name']} ({q['name']})"
                except GameError:
                    s += f" na gracza {q['name']}"
            else:
                s += f" na gracza {q['name']}"
        elif act.get("discard_organ") and c["kind"] == "itsalive":
            do = next((x for x in self.organ_discard if x["uid"] == act["discard_organ"]), None)
            if do:
                s += f" (wskrzesza: {ORGAN_INFO[do['key']]['name']})"
        return s

    def require_turn(self, p):
        if self.phase != "play":
            raise GameError("Gra nie jest aktywna")
        if self.current()["id"] != p["id"]:
            raise GameError("To nie jest Twoja tura")
        if not self.table_free() or self.turn_over:
            raise GameError("Poczekaj na zakończenie bieżącej akcji")
        if self.is_incapacitated(p):
            raise GameError("Nie możesz teraz wykonać ruchu")

    def act_play(self, pid, data):
        p = self.P(pid)
        if self.phase != "play":
            raise GameError("Gra nie jest aktywna")
        card = self.hand_card(p, data.get("card"))
        k = card["kind"]
        is_instant = bool(card.get("instant"))
        if not is_instant:
            self.require_turn(p)
        else:
            if not self.table_free():
                raise GameError("Poczekaj na zakończenie bieżącej akcji")
            if self.is_incapacitated(p):
                raise GameError("Nie możesz teraz zagrywać kart")
        if not self.playable(p, card):
            raise GameError("Tej karty nie można teraz zagrać")

        act = {"actor": pid, "card": card, "instant": is_instant}
        if k in ("affliction", "wild", "necrosis", "outbreak", "transplant"):
            q = self.P(data.get("target_pid"))
            o = self.find_organ(q, data.get("target_organ"))
            if (q["id"], o["uid"]) not in self.organ_targets_for(p, card):
                raise GameError("Nieprawidłowy cel dla tej karty")
            act.update(target_pid=q["id"], target_organ=o["uid"])
        elif k == "vaccine":
            if p.get("vaccinated", 0) > 0:
                raise GameError("Jesteś już chroniony Szczepionką")
        elif k in ("medicine", "miracle"):
            max_n = 1 if k == "medicine" else 2
            picks = data.get("afflictions") or []
            if not 1 <= len(picks) <= max_n:
                raise GameError(f"Wybierz {'1 schorzenie' if max_n == 1 else '1 lub 2 schorzenia'} ze swoich organów")
            mine = {a["uid"] for o in p["organs"] for a in o["afflictions"]}
            if any(x not in mine for x in picks) or len(set(picks)) != len(picks):
                raise GameError("Możesz leczyć tylko własne schorzenia")
            act.update(afflictions=picks)
        elif k == "itsalive":
            ouid = data.get("discard_organ")
            rev = self.revivable_organs()
            target_o = next((x for x in rev if x["uid"] == ouid), rev[0] if rev and not ouid else None)
            if not target_o:
                raise GameError("Wybierz prawidłowy odrzucony organ (inny niż Dziki Organ)")
            act.update(discard_organ=target_o["uid"])
        elif k in ("sedate", "narcolepsy", "cold"):
            q = self.P(data.get("target_pid"))
            if q not in self.opponents(p):
                raise GameError("Wybierz dostępnego przeciwnika")
            if k == "cold" and not q["hand"]:
                raise GameError("Ten przeciwnik nie ma kart na ręce")
            act.update(target_pid=q["id"])
        elif k in ("reverse", "bythebook", "chartmixup", "audit", "research", "cryo"):
            pass
        else:
            raise GameError("Tej karty nie można zagrać w ten sposób")

        p["hand"].remove(card)
        if is_instant:
            # Zgodnie z instrukcją: po zagraniu karty Natychmiastowej 🔥 od razu dobierasz kartę zastępczą
            self.draw_one(p)

        if card.get("unblockable"):
            self.say("▶ " + self.describe(act) + " (nie można zablokować!)")
            self.resolve(act)
        else:
            self.open_reaction(act)
        self.bump()

    def act_discard(self, pid, data):
        p = self.P(pid)
        self.require_turn(p)
        uids = data.get("cards") or []
        if not 1 <= len(uids) <= 2 or len(set(uids)) != len(uids):
            raise GameError("Wybierz 1 lub 2 karty do wymiany")
        if self.options["play_all"] and self.has_turn_playable(p):
            raise GameError("Tryb zaawansowany: musisz najpierw zagrać wszystkie grywalne karty")
        if self.options["play_all"] and self.moves_this_turn > 0:
            raise GameError("Zamiast tego kliknij Zakończ turę")
        cards = [self.hand_card(p, u) for u in uids]
        if any(c["kind"] == "cold" for c in cards):
            raise GameError("Przeziębienia nie można odrzucić — musisz przekazać je przeciwnikowi!")
        for c in cards:
            p["hand"].remove(c)
            self.to_discard(c)
        for _ in cards:
            self.draw_one(p)
        self.say(f"{p['name']} wymienia {len(cards)} kart(y).")
        self.end_turn_internal()
        self.progress()
        self.bump()

    def act_end_turn(self, pid, data):
        p = self.P(pid)
        self.require_turn(p)
        if self.has_turn_playable(p):
            if self.options["play_all"]:
                raise GameError("Tryb zaawansowany: musisz zagrać wszystkie grywalne karty")
            if self.swappable_cards(p):
                raise GameError("Masz grywalną kartę — zagraj ją lub wymień do 2 kart")
        self.say(f"{p['name']} kończy turę." if self.moves_this_turn else f"{p['name']} pasuje.")
        self.end_turn_internal()
        self.progress()
        self.bump()

    def act_poison(self, pid, data):
        if not self.poison_queue or self.poison_queue[0]["pid"] != pid:
            raise GameError("Nie masz nic do wyboru")
        p = self.P(pid)
        o = self.find_organ(p, data.get("organ"))
        self.remove_organ(p, o, "został zniszczony przez Zatrucie")
        self.poison_queue.pop(0)
        self.check_all()
        self.progress()
        self.bump()

    # --- kontrola kliniczna (Clinical Audit!)
    def auto_finish_audit(self):
        ap = self.audit_prompt
        self.audit_prompt = None
        actor = self.P(ap["actor"])
        for qid in ap["targets"]:
            q = self.P(qid)
            if q["alive"] and q.get("cryo", 0) <= 0 and q["hand"]:
                c = random.choice(q["hand"])
                q["hand"].remove(c)
                self.to_discard(c)
                self.say(f"📋 Kontrola kliniczna ({actor['name']}): odrzucono {c['name']} od {q['name']}.")
        self.after_move(was_instant=ap["was_instant"])
        self.bump()

    def act_audit(self, pid, data):
        ap = self.audit_prompt
        if not ap or ap["actor"] != pid:
            raise GameError("Brak aktywnej Kontroli Klinicznej")
        picks = data.get("picks") or {}
        actor = self.P(pid)
        chosen = []
        for qid in ap["targets"]:
            q = self.P(qid)
            if not q["alive"] or q.get("cryo", 0) > 0 or not q["hand"]:
                continue
            cuid = picks.get(qid)
            if cuid == "__skip__":
                continue
            if not cuid:
                raise GameError(f"Wybierz po 1 karcie do odrzucenia od każdego gracza (brakuje: {q['name']})")
            c = self.hand_card(q, cuid)
            chosen.append((q, c))
        self.audit_prompt = None
        for q, c in chosen:
            q["hand"].remove(c)
            self.to_discard(c)
            self.say(f"📋 Kontrola kliniczna ({actor['name']}): odrzucono {c['name']} z ręki {q['name']}.")
        self.after_move(was_instant=ap["was_instant"])
        self.progress()
        self.bump()

    # --- badania (Research!)
    def auto_finish_research(self):
        rp = self.research_prompt
        self.research_prompt = None
        actor = self.P(rp["actor"])
        avail = self.researchable_cards()
        if actor["alive"] and avail:
            picked = avail[-1]
            self.discard.remove(picked)
            actor["hand"].append(picked)
            self.say(f"🔎 Badania ({actor['name']}): pobrano kartę ze stosu odrzuconych.")
        self.to_discard(rp["card"])
        self.after_move(was_instant=False)
        self.bump()

    def act_research(self, pid, data):
        rp = self.research_prompt
        if not rp or rp["actor"] != pid:
            raise GameError("Brak aktywnych Badań")
        actor = self.P(pid)
        cuid = data.get("card")
        picked = next((c for c in self.researchable_cards() if c["uid"] == cuid), None)
        if not picked:
            raise GameError("Wybierz kartę ze stosu odrzuconych")
        self.research_prompt = None
        self.discard.remove(picked)
        actor["hand"].append(picked)
        self.to_discard(rp["card"])
        self.say(f"🔎 {actor['name']} wymienił(a) Badania na kartę {picked['name']} ze stosu odrzuconych.")
        self.after_move(was_instant=False)
        self.progress()
        self.bump()

    # --- przerzuty (Metastasis!) oraz zaraźliwy kontratak (Contagious!)
    def act_prompt(self, pid, data):
        pr = self.prompt
        if not pr or pr["actor"] != pid:
            raise GameError("Brak aktywnej reakcji")
        p = self.P(pid)
        if data.get("skip"):
            was_inst = pr["was_instant"]
            self.prompt_queue.pop(0)
            if not self.prompt_queue:
                self.after_move(was_instant=was_inst)
            self.progress()
            self.bump()
            return
        expected_kind = pr["kind"]
        card = self.hand_card(p, data.get("card"))
        if card["kind"] != expected_kind:
            raise GameError("Nieprawidłowa karta reakcji")
        q = self.P(data.get("target_pid"))
        if q not in self.opponents(p):
            raise GameError("Wybierz dostępnego przeciwnika")
        if expected_kind == "metastasis":
            if q.get("vaccinated", 0) > 0:
                raise GameError("Ten gracz jest chroniony Szczepionką przed Przerzutami")
            if q["id"] != pr["target_pid"]:
                raise GameError("Przerzuty muszą trafić w inny organ TEGO SAMEGO przeciwnika")
        o = self.find_organ(q, data.get("target_organ"))
        if expected_kind == "metastasis" and o["uid"] == pr["exclude"]:
            raise GameError("Wybierz INNY organ niż ten zaatakowany przed chwilą")

        was_inst = pr["was_instant"]
        self.prompt_queue.pop(0)
        p["hand"].remove(card)
        self.draw_one(p)
        self.open_reaction({
            "actor": pid, "card": card, "target_pid": q["id"],
            "target_organ": o["uid"], "followup": True, "instant": was_inst,
        })
        self.bump()

    # ------------------------------------------------------------ reakcje (Immunity Boost!)
    def last_actor(self):
        pend = self.pending
        return pend["chain"][-1]["pid"] if pend["chain"] else pend["action"]["actor"]

    def reaction_watchers(self):
        if not self.pending:
            return []
        la = self.last_actor()
        return [q["id"] for q in self.alive() if q["id"] != la and not self.is_incapacitated(q)]

    def eligible_blockers(self):
        if not self.pending:
            return []
        la = self.last_actor()
        return [
            q["id"] for q in self.alive()
            if q["id"] != la and not self.is_incapacitated(q)
            and any(c["kind"] == "immunity" for c in q["hand"])
        ]

    def open_reaction(self, act):
        self.pending = {
            "action": act, "chain": [], "passed": set(),
            "deadline": time.time() + REACTION_SECONDS, "id": nid("r"),
        }
        self.say("▶ " + self.describe(act))
        if not self.reaction_watchers():
            self.close_reaction()

    def act_react(self, pid, data):
        pend = self.pending
        if not pend or data.get("rid") != pend["id"]:
            raise GameError("Nie ma na co reagować")
        if data.get("block"):
            if pid not in self.eligible_blockers():
                raise GameError("Nie możesz teraz zagrać Wzmocnienia Odporności")
            p = self.P(pid)
            card = next(c for c in p["hand"] if c["kind"] == "immunity")
            p["hand"].remove(card)
            self.to_discard(card)
            pend["chain"].append({"pid": pid, "card": card})
            pend["passed"] = set()
            pend["deadline"] = time.time() + REACTION_SECONDS
            pend["id"] = nid("r")
            self.say(f"🛡️ {p['name']} zagrywa WZMOCNIENIE ODPORNOŚCI i blokuje!")
            self.draw_one(p)
        else:
            if pid not in self.reaction_watchers():
                raise GameError("Nie możesz teraz spasować reakcji")
            pend["passed"].add(pid)
        self.progress()
        self.bump()

    def close_reaction(self):
        pend = self.pending
        self.pending = None
        act = pend["action"]
        blocked = len(pend["chain"]) % 2 == 1
        if blocked:
            blocker_name = self.P(pend["chain"][-1]["pid"])["name"]
            ac = act["card"]
            actor = self.P(act["actor"])
            self.last_event = {
                "type": "blocked",
                "card": {"name": ac["name"], "cat": ac["cat"], "img": ac["img"]},
                "blocker": blocker_name,
                "v": self.version + 1,
            }
            if ac["kind"] == "cold" and actor["alive"]:
                actor["hand"].append(ac)
                self.say(f"✋ Przeziębienie zostało ZABLOKOWANE i wraca na rękę gracza {actor['name']}!")
            else:
                self.to_discard(ac)
                self.say(f"✋ Karta {ac['name']} została ZABLOKOWANA.")
            if not self.prompt_queue:
                self.after_move(was_instant=act.get("instant", False))
            self.bump()
            return
        self.resolve(act)
        self.bump()

    # ------------------------------------------------------------ obrażenia na organie
    def apply_attack_to_organ(self, q, o, card):
        oname = ORGAN_INFO[o["key"]]["name"]
        if q.get("cryo", 0) > 0:
            self.last_event = {
                "type": "blocked",
                "card": {"name": card["name"], "cat": card["cat"], "img": card["img"]},
                "blocker": "Kriokonserwacja",
                "v": self.version + 1,
            }
            self.to_discard(card)
            self.say(f"🧊 {q['name']} jest w Kriokonserwacji i jest niewrażliwy na {card['name']}!")
            return False
        if q.get("vaccinated", 0) > 0 and card["kind"] in VACCINE_BLOCKED_KINDS:
            self.last_event = {
                "type": "blocked",
                "card": {"name": card["name"], "cat": card["cat"], "img": card["img"]},
                "blocker": "Szczepionka",
                "v": self.version + 1,
            }
            self.to_discard(card)
            self.say(f"💉 {q['name']} jest chroniony Szczepionką i odbija atak ({card['name']})!")
            return False
        k = card["kind"]
        if k == "necrosis" or (k == "affliction" and card.get("removes") and
                               (o["key"] in card["removes"] or o["key"] == "wild")):
            if o["key"] == "wild":
                card = dict(card, weight=2)
                o["afflictions"].append(card)
                self.say(f"{card['name']} liczy się jako 2 schorzenia na Dzikim Organie.")
            else:
                self.to_discard(card)
                self.remove_organ(q, o, f"został USUNIĘTY przez {card['name']}")
        else:
            card = dict(card, weight=1)
            o["afflictions"].append(card)
        if o in q["organs"] and self.aff_count(o) >= self.need_for(o):
            self.remove_organ(q, o, f"uległ po {self.aff_count(o)} schorzeniach")
        elif o in q["organs"]:
            self.say(f"{oname} ({q['name']}): {self.aff_count(o)}/{self.need_for(o)} schorzeń.")
        return True

    # ------------------------------------------------------------ rozstrzygnięcie efektu
    def resolve(self, act):
        p = self.P(act["actor"])
        card = act["card"]
        k = card["kind"]
        was_instant = bool(act.get("instant"))
        ev_tpid = act.get("target_pid") or (p["id"] if k in ("vaccine", "medicine", "miracle", "itsalive", "cryo") else None)
        ev_torg = act.get("target_organ") or act.get("own_organ")

        if k in ATTACK_KINDS:
            q = self.P(act["target_pid"])
            try:
                o = self.find_organ(q, act["target_organ"])
            except GameError:
                o = None
            hit = False
            if o is None or not q["alive"]:
                self.to_discard(card)
                self.say(f"{card['name']} nie trafia — cel już zniknął.")
            else:
                hit = self.apply_attack_to_organ(q, o, card)
            self.check_all()
            if hit:
                self.last_event = {
                    "type": "resolved",
                    "card": {"name": card["name"], "cat": card["cat"], "kind": k, "img": card["img"]},
                    "actor": p["id"], "target_pid": q["id"], "target_organ": act.get("target_organ"),
                    "v": self.version + 1,
                }
            if hit and self.phase == "play":
                # 1) Przerzuty (Metastasis!) — po ataku Schorzeniem lub Dziką Chorobą na inny organ TEGO SAMEGO gracza
                if k in ("affliction", "wild", "outbreak") and not act.get("followup") and not self.is_incapacitated(p):
                    if any(c["kind"] == "metastasis" for c in p["hand"]) and q["alive"] and q.get("cryo", 0) <= 0 and q.get("vaccinated", 0) <= 0:
                        other_orgs = [x for x in q["organs"] if x["uid"] != act["target_organ"]]
                        if other_orgs:
                            self.prompt_queue.append({
                                "kind": "metastasis", "actor": p["id"], "target_pid": q["id"],
                                "exclude": act["target_organ"], "was_instant": was_instant,
                                "deadline": time.time() + PROMPT_SECONDS,
                            })
                # 2) Zaraźliwy! (Contagious!) — działa także na graczy ze Szczepionką, ale NIE na Kriokonserwację!
                if q["alive"] and not self.is_incapacitated(q) and any(c["kind"] == "contagious" for c in q["hand"]):
                    valid_counter = any(bool(opp["organs"]) for opp in self.opponents(q))
                    if valid_counter and not any(pr["kind"] == "contagious" and pr["actor"] == q["id"] for pr in self.prompt_queue):
                        self.prompt_queue.append({
                            "kind": "contagious", "actor": q["id"], "target_pid": None,
                            "exclude": None, "was_instant": was_instant,
                            "deadline": time.time() + PROMPT_SECONDS,
                        })
                if self.prompt_queue:
                    return
            if not self.prompt_queue:
                self.after_move(was_instant=was_instant)
            return

        if k in ("medicine", "miracle"):
            n = 0
            for o in p["organs"]:
                for a in list(o["afflictions"]):
                    if a["uid"] in act["afflictions"]:
                        o["afflictions"].remove(a)
                        self.to_discard(a)
                        n += 1
            self.to_discard(card)
            self.say(f"💧 {p['name']} ({card['name']}) wyleczył(a) {n} schorzenie/a.")
        elif k == "vaccine":
            p["vaccinated"] = 2
            p.setdefault("vaccine_cards", []).append(card)
            self.say(f"💉 {p['name']} przyjmuje Szczepionkę! Przez 2 tury jest niewrażliwy(a) na karty Schorzeń, Dzikie oraz Martwicę.")
        elif k == "cryo":
            p["cryo"] = 2
            self.to_discard(card)
            self.say(f"🧊 {p['name']} wchodzi w Kriokonserwację! Niewrażliwy(a) na ruchy rywali i pomija 2 własne tury.")
            if self.current() and self.current()["id"] == p["id"]:
                self.turn_over = True
        elif k == "sedate":
            q = self.P(act["target_pid"])
            q["sedated"] = q.get("sedated", 0) + 2
            self.to_discard(card)
            self.say(f"😴 {q['name']} został(a) Uśpiony(a) na 2 tury (nie może grać ani się bronić)!")
        elif k == "narcolepsy":
            q = self.P(act["target_pid"])
            if self.current() and self.current()["id"] == q["id"] and not self.turn_over:
                q["mute_round"] = True
                self.turn_over = True
                self.say(f"😴 Narkolepsja! {q['name']} natychmiast zasypia i traci bieżącą kolejkę!")
            else:
                q["sedated"] = q.get("sedated", 0) + 1
                self.say(f"😴 Narkolepsja! {q['name']} nie może wykonać żadnego ruchu ani obrony przez najbliższą kolejkę!")
            self.to_discard(card)
        elif k == "reverse":
            self.direction *= -1
            dir_txt = "zgodnie z ruchem wskazówek zegara ↻" if self.direction == 1 else "przeciwnie do wskazówek zegara ↺"
            self.to_discard(card)
            self.say(f"🔄 Odwrócenie Trzewi (Situs Inversus)! Nowy kierunek gry: {dir_txt}.")
        elif k == "transplant":
            q = self.P(act["target_pid"])
            try:
                theirs = self.find_organ(q, act["target_organ"])
                q["organs"].remove(theirs)
                p["organs"].append(theirs)
                self.finish_card(card)
                self.say(f"🫀 Przeszczep! {p['name']} zabiera {ORGAN_INFO[theirs['key']]['name']} od gracza {q['name']}! (karta użyta 1× na grę)")
                ev_torg = theirs["uid"]
                ev_tpid = p["id"]
            except GameError:
                self.to_discard(card)
                self.say("Przeszczep nie powiódł się — organ już zniknął.")
            self.check_all()
        elif k == "itsalive":
            rev = self.revivable_organs()
            picked = next((x for x in rev if x["uid"] == act.get("discard_organ")), rev[0] if rev else None)
            if picked:
                self.organ_discard.remove(picked)
                picked["afflictions"] = []
                p["organs"].append(picked)
                self.finish_card(card)
                self.say(f"⚡ TO ŻYJE! {p['name']} wskrzesza {ORGAN_INFO[picked['key']]['name']} ze stosu odrzuconych organów! (1× na grę)")
                ev_torg = picked["uid"]
            else:
                self.to_discard(card)
                self.say("Brak organów możliwych do wskrzeszenia.")
        elif k == "cold":
            q = self.P(act["target_pid"])
            if q["alive"] and q.get("cryo", 0) <= 0 and q["hand"]:
                stolen = random.choice(q["hand"])
                q["hand"].remove(stolen)
                p["hand"].append(stolen)
                q["hand"].append(card)
                self.say(f"🤧 {p['name']} przekazał(a) Przeziębienie graczowi {q['name']} i zabrał(a) mu losową kartę!")
            else:
                p["hand"].append(card)
        elif k == "bythebook":
            self.to_discard(card)
            total_disc = 0
            for q in self.alive():
                if q["id"] != p["id"] and q.get("cryo", 0) > 0:
                    continue
                drop = [c for c in q["hand"] if c["kind"] not in ("affliction", "cold")]
                for c in drop:
                    q["hand"].remove(c)
                    self.to_discard(c)
                    total_disc += 1
            self.say(f"📋 Zgodnie z Przepisami! Gracze odrzucili łącznie {total_disc} kart niebędących zwykłymi Schorzeniami.")
        elif k == "chartmixup":
            self.to_discard(card)
            participants = [q for q in self.alive() if q["id"] == p["id"] or q.get("cryo", 0) <= 0]
            for q in participants:
                for c in q["hand"]:
                    self.to_discard(c)
                q["hand"] = []
            # Tasujemy wyłącznie stos kart odrzuconych (nie łączymy z główną talią dobierania!)
            poisons = [c for c in self.discard if c["kind"] == "poison"]
            pool = [c for c in self.discard if c["kind"] != "poison"]
            random.shuffle(pool)
            for _ in range(5):
                for q in participants:
                    if pool:
                        q["hand"].append(pool.pop())
            # Reszta kart ze stosu odrzuconych nadal zostaje na stosie odrzuconych
            self.discard = poisons + pool
            random.shuffle(self.discard)
            self.say(f"📋 Pomylone Karty! Przetasowano stos kart odrzuconych i rozdano z niego karty (na stosie odrzuconych pozostało: {len(self.discard)}).")
        elif k == "audit":
            self.to_discard(card)
            targets = [q["id"] for q in self.opponents(p) if q["hand"]]
            if targets:
                self.audit_prompt = {
                    "actor": p["id"], "targets": targets,
                    "was_instant": was_instant,
                    "deadline": time.time() + AUDIT_SECONDS,
                }
                return
        elif k == "research":
            avail = self.researchable_cards()
            if avail:
                self.research_prompt = {
                    "actor": p["id"], "card": card,
                    "deadline": time.time() + RESEARCH_SECONDS,
                }
                return
            self.to_discard(card)

        self.last_event = {
            "type": "resolved",
            "card": {"name": card["name"], "cat": card["cat"], "kind": k, "img": card["img"]},
            "actor": p["id"], "target_pid": ev_tpid, "target_organ": ev_torg,
            "v": self.version + 1,
        }
        self.after_move(was_instant=was_instant)

    # ------------------------------------------------------------ narzędzia gospodarza
    def act_skip(self, pid, data):
        if pid != self.host:
            raise GameError("Tylko gospodarz może pominąć turę")
        if self.phase != "play":
            raise GameError("Gra nie jest aktywna")
        cur = self.current()
        self.say(f"Gospodarz pominął turę gracza {cur['name']}.")
        if self.pending:
            self.to_discard(self.pending["action"]["card"])
            self.pending = None
        if self.research_prompt:
            self.to_discard(self.research_prompt["card"])
            self.research_prompt = None
        self.prompt_queue = []
        self.audit_prompt = None
        self.poison_queue = [x for x in self.poison_queue if x["pid"] != cur["id"]]
        self.end_turn_internal()
        self.progress()
        self.bump()

    def act_rematch(self, pid, data):
        if pid != self.host:
            raise GameError("Tylko gospodarz może wrócić do poczekalni")
        self.phase = "lobby"
        self.players = [p for p in self.players if not p.get("left")]
        self.say("Powrót do poczekalni.")
        self.bump()

    ACTIONS = {
        "play": "act_play", "discard": "act_discard", "end_turn": "act_end_turn",
        "poison": "act_poison", "prompt": "act_prompt", "metastasis": "act_prompt",
        "react": "act_react", "audit": "act_audit", "research": "act_research",
        "skip": "act_skip", "rematch": "act_rematch",
    }

    def dispatch(self, pid, action, data):
        if action == "start":
            return self.start(pid)
        if action == "options":
            return self.set_options(pid, data)
        if action == "leave":
            return self.remove_player(pid)
        if action == "kick":
            if pid != self.host:
                raise GameError("Tylko gospodarz może wyrzucić gracza")
            return self.remove_player(data.get("target_pid"))
        fn = self.ACTIONS.get(action)
        if not fn:
            raise GameError("Nieznana akcja")
        getattr(self, fn)(pid, data)

    # ------------------------------------------------------------ widok dla klienta
    def organ_view(self, o):
        return {
            "uid": o["uid"], "key": o["key"],
            "afflictions": [
                {"uid": a["uid"], "name": a["name"], "en": a.get("en", ""), "img": a["img"],
                 "weight": a.get("weight", 1), "kind": a["kind"]}
                for a in o["afflictions"]
            ],
            "count": self.aff_count(o), "need": self.need_for(o),
        }

    def view(self, pid):
        me = next((p for p in self.players if p["id"] == pid), None)
        players = []
        for p in self.players:
            players.append({
                "id": p["id"], "name": p["name"], "alive": p["alive"],
                "sedated": p.get("sedated", 0) + (1 if p.get("mute_round") else 0),
                "cryo": p.get("cryo", 0),
                "vaccinated": p.get("vaccinated", 0),
                "hand_count": len(p["hand"]), "host": p["id"] == self.host,
                "online": time.time() - p.get("last_seen", 0) < 40,
                "organs": [self.organ_view(o) for o in p["organs"]],
            })
        top_disc = self.discard[-1] if self.discard else None
        v = {
            "room": self.room_id, "version": self.version, "phase": self.phase,
            "options": self.options, "players": players, "host": self.host,
            "you": pid, "log": [l["msg"] for l in self.log[-40:]],
            "deck": len(self.deck), "discard": len(self.discard),
            "discard_top": top_disc["name"] if top_disc else None,
            "discard_top_cat": top_disc["cat"] if top_disc else None,
            "discard_top_img": top_disc["img"] if top_disc else None,
            "organ_discard": len(self.organ_discard),
            "revivable_organs": [
                {"uid": o["uid"], "key": o["key"], "name": ORGAN_INFO[o["key"]]["name"], "img": ORGAN_INFO[o["key"]]["img"]}
                for o in self.revivable_organs()
            ],
            "direction": self.direction,
            "winner": self.winner,
            "turn": self.current()["id"] if self.players and self.phase == "play" else None,
            "turn_over": self.turn_over, "moves": self.moves_this_turn,
            "last_event": self.last_event, "now": time.time(),
        }
        if self.pending:
            pend = self.pending
            ac = pend["action"]["card"]
            v["pending"] = {
                "id": pend["id"], "text": self.describe(pend["action"]),
                "actor_name": self.P(pend["action"]["actor"])["name"],
                "target_pid": pend["action"].get("target_pid") or pend["action"]["actor"],
                "target_organ": pend["action"].get("target_organ") or pend["action"].get("own_organ"),
                "card": {
                    "name": ac["name"], "en": ac.get("en", ""), "cat": ac["cat"],
                    "kind": ac["kind"], "img": ac["img"],
                    "targets": ac.get("targets", []), "removes": ac.get("removes", []),
                },
                "blocks": [self.P(c["pid"])["name"] for c in pend["chain"]],
                "deadline": pend["deadline"],
                "can_block": pid in self.eligible_blockers() and pid not in pend["passed"],
                "can_pass": pid in self.reaction_watchers() and pid not in pend["passed"],
            }
        if self.prompt:
            pr = self.prompt
            v["prompt"] = {
                "kind": pr["kind"], "actor": pr["actor"],
                "target_pid": pr["target_pid"], "exclude": pr["exclude"],
                "deadline": pr["deadline"],
            }
        if self.audit_prompt:
            ap = self.audit_prompt
            av = {"actor": ap["actor"], "deadline": ap["deadline"], "targets": ap["targets"]}
            if pid == ap["actor"]:
                av["hands"] = {
                    qid: [
                        {"uid": c["uid"], "name": c["name"], "en": c.get("en", ""),
                         "cat": c["cat"], "img": c["img"], "text": c["text"]}
                        for c in self.P(qid)["hand"]
                    ]
                    for qid in ap["targets"]
                    if self.P(qid)["alive"] and self.P(qid).get("cryo", 0) <= 0 and self.P(qid)["hand"]
                }
            v["audit"] = av
        if self.research_prompt:
            rp = self.research_prompt
            rv = {"actor": rp["actor"], "deadline": rp["deadline"]}
            if pid == rp["actor"]:
                rv["cards"] = [
                    {"uid": c["uid"], "name": c["name"], "en": c.get("en", ""),
                     "cat": c["cat"], "img": c["img"], "text": c["text"]}
                    for c in reversed(self.researchable_cards())
                ]
            v["research"] = rv
        if self.poison_queue:
            v["poison"] = {"pid": self.poison_queue[0]["pid"], "deadline": self.poison_queue[0]["deadline"]}
        if me:
            hand = []
            for c in me["hand"]:
                hc = {
                    k: c[k] for k in (
                        "uid", "slug", "img", "kind", "cat", "name", "en",
                        "targets", "removes", "instant", "unblockable", "once", "text", "flavor",
                    )
                }
                hc["playable"] = self.phase == "play" and self.playable(me, c)
                hc["swappable"] = c["kind"] != "cold"
                hc["organ_targets"] = [list(t) for t in self.organ_targets_for(me, c)] if self.phase == "play" else []
                hand.append(hc)
            v["hand"] = hand
            v["has_playable"] = self.phase == "play" and self.has_turn_playable(me)
        v["organ_info"] = ORGAN_INFO
        v["catalog"] = CATALOG_CACHE
        return v
