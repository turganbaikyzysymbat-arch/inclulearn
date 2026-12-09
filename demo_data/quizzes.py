"""Predefined demo quizzes (prepared in advance; used by the Quiz Generator in DEMO MODE).

Question types: mc (multiple choice), tf (true/false), short (short answer;
accepted answers separated by '|', compared case-insensitively).
"""


def mc(q, options, answer, explanation):
    return {"type": "mc", "q": q, "options": options, "answer": answer, "explanation": explanation}


def tf(q, answer, explanation):
    return {"type": "tf", "q": q, "options": ["True", "False"], "answer": "true" if answer else "false", "explanation": explanation}


def short(q, answer, explanation):
    return {"type": "short", "q": q, "options": [], "answer": answer, "explanation": explanation}


QUIZZES = [
    {
        "key": "math-fractions", "subject": "math", "grade": 5, "difficulty": "easy",
        "title": "Fractions: parts of a whole", "topic": "Fractions",
        "keywords": ["fraction", "бөлшек", "дроб"],
        "questions": [
            mc("In the fraction 3/4, what is the denominator?", ["3", "4", "7", "1"], "4", "The denominator is the bottom number: it shows how many equal parts the whole has."),
            mc("A pizza is cut into 8 equal slices. You eat 3. What fraction did you eat?", ["3/5", "8/3", "3/8", "5/8"], "3/8", "3 slices out of 8 equal slices = 3/8."),
            tf("1/2 and 2/4 show the same amount.", True, "Both show half of the whole, so they are equivalent fractions."),
            tf("In 5/6, the numerator is 6.", False, "The numerator is the top number, 5."),
            mc("Which fraction is the largest?", ["1/4", "1/3", "1/2", "1/8"], "1/2", "With the same numerator, the smaller the denominator, the bigger each part."),
            short("Write one half as a fraction.", "1/2|½", "One half is written 1/2."),
            tf("7/5 is a proper fraction.", False, "In a proper fraction the numerator is smaller than the denominator; 7/5 is improper."),
            mc("What is 1/4 of 20?", ["4", "5", "10", "16"], "5", "20 divided into 4 equal parts gives 5 in each part."),
        ],
    },
    {
        "key": "math-equations", "subject": "math", "grade": 6, "difficulty": "medium",
        "title": "Solving linear equations", "topic": "Equations",
        "keywords": ["equation", "теңдеу", "уравнен", "algebra", "алгебра"],
        "questions": [
            mc("Solve: x + 7 = 15", ["x = 22", "x = 8", "x = 7", "x = 15"], "x = 8", "Subtract 7 from both sides: x = 15 − 7 = 8."),
            mc("Solve: 3x = 21", ["x = 7", "x = 18", "x = 24", "x = 63"], "x = 7", "Divide both sides by 3: x = 7."),
            mc("Solve: 2x + 5 = 13", ["x = 9", "x = 4", "x = 8", "x = 6.5"], "x = 4", "2x = 8, so x = 4."),
            tf("To keep an equation balanced, we must do the same operation on both sides.", True, "This is the main rule for solving equations."),
            short("Solve: 5x − 10 = 25. x = ?", "7|x=7|x = 7", "5x = 35, so x = 7."),
            tf("x = 3 is a solution of 4x − 2 = 12.", False, "4 · 3 − 2 = 10, not 12."),
            mc("Which equation has the solution x = 2?", ["3x + 1 = 8", "5x − 4 = 6", "x + 9 = 12", "2x = 6"], "5x − 4 = 6", "5 · 2 − 4 = 6."),
            short("Solve: x / 4 = 6. x = ?", "24|x=24|x = 24", "Multiply both sides by 4: x = 24."),
        ],
    },
    {
        "key": "math-percent", "subject": "math", "grade": 6, "difficulty": "hard",
        "title": "Percentages in real life", "topic": "Percentages",
        "keywords": ["percent", "пайыз", "процент"],
        "questions": [
            mc("What is 25% of 80?", ["15", "20", "25", "40"], "20", "25% = 1/4, and 80 ÷ 4 = 20."),
            mc("A jacket costs 10 000 tenge. It is 30% off. What is the new price?", ["3 000", "7 000", "9 700", "13 000"], "7 000", "30% of 10 000 = 3 000; 10 000 − 3 000 = 7 000."),
            tf("50% is the same as one half.", True, "50/100 = 1/2."),
            short("Write 0.4 as a percentage.", "40%|40", "Multiply by 100: 0.4 × 100 = 40%."),
            mc("A class has 20 students; 15 passed. What percentage passed?", ["15%", "60%", "75%", "85%"], "75%", "15/20 = 0.75 = 75%."),
            tf("A 10% increase followed by a 10% decrease returns the original value.", False, "100 → 110 → 99. The second 10% is taken from a bigger number."),
        ],
    },
    {
        "key": "inf-algorithms", "subject": "informatics", "grade": 6, "difficulty": "easy",
        "title": "Algorithms and their properties", "topic": "Algorithms",
        "keywords": ["algorithm", "алгоритм", "flowchart", "блок-схема"],
        "questions": [
            mc("What is an algorithm?", ["A type of computer", "A sequence of clear steps to solve a problem", "A programming language", "A picture"], "A sequence of clear steps to solve a problem", "An algorithm is an ordered set of precise instructions."),
            tf("An algorithm must finish after a limited number of steps.", True, "This property is called finiteness."),
            mc("Which is the best everyday example of an algorithm?", ["A dream", "A recipe", "A colour", "A song title"], "A recipe", "A recipe lists ordered steps that lead to a result."),
            tf("\"Cook something tasty\" is a precise instruction.", False, "It is not clear what exactly to do, so it is not precise."),
            mc("In a flowchart, which shape usually shows a decision (yes/no)?", ["Rectangle", "Oval", "Diamond (rhombus)", "Circle"], "Diamond (rhombus)", "Decisions are drawn as diamonds with two exits."),
            short("What do we call an algorithm written in a programming language?", "program|a program|computer program", "An algorithm for a computer is a program."),
            tf("The same algorithm with the same input always gives the same result.", True, "This property is called determinacy."),
            mc("What comes first when solving a problem with an algorithm?", ["Check the result", "Write code", "Understand the problem", "Run the program"], "Understand the problem", "You must understand the problem before planning the steps."),
        ],
    },
    {
        "key": "inf-python", "subject": "informatics", "grade": 7, "difficulty": "medium",
        "title": "Python basics: variables and loops", "topic": "Programming basics",
        "keywords": ["python", "programming", "бағдарлама", "программир", "loop", "цикл", "variable", "айнымалы", "переменн"],
        "questions": [
            mc("What does print(2 + 3) show?", ["2 + 3", "5", "23", "Error"], "5", "Python calculates 2 + 3 and prints the result."),
            mc("How many times does `for i in range(4):` repeat?", ["3", "4", "5", "Forever"], "4", "range(4) gives 0, 1, 2, 3 — four values."),
            tf("In Python, indentation (spaces) shows which lines are inside a loop.", True, "Indented lines form the loop body."),
            short("score = 5, then score = score + 2. What is score now?", "7", "5 + 2 = 7."),
            mc("Which is a correct variable assignment?", ["5 = x", "x = 5", "x == 5", "var x 5"], "x = 5", "= puts the value on the right into the variable on the left."),
            tf("input() always returns a number.", False, "input() returns text (a string); use int() to convert it."),
            mc("What is the output? for i in range(1, 4): print(i)", ["1 2 3", "0 1 2 3", "1 2 3 4", "4"], "1 2 3", "range(1, 4) starts at 1 and stops before 4."),
            short("Which keyword starts a loop that repeats while a condition is true?", "while", "while repeats as long as its condition is true."),
        ],
    },
    {
        "key": "bio-photosynthesis", "subject": "biology", "grade": 7, "difficulty": "medium",
        "title": "Photosynthesis", "topic": "Photosynthesis",
        "keywords": ["photosynthesis", "фотосинтез", "plant", "өсімдік", "растен"],
        "questions": [
            mc("Which gas do plants take in for photosynthesis?", ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "Carbon dioxide", "Plants absorb carbon dioxide through small pores in their leaves."),
            mc("Which substance catches sunlight?", ["Glucose", "Chlorophyll", "Starch", "Water"], "Chlorophyll", "Chlorophyll is the green pigment in chloroplasts."),
            tf("Photosynthesis produces oxygen.", True, "Oxygen is released into the air as a product."),
            tf("Photosynthesis can happen in complete darkness.", False, "Light energy is required."),
            short("What sugar do plants produce during photosynthesis?", "glucose", "Glucose is made and used for energy or stored as starch."),
            mc("Where in the cell does photosynthesis mainly take place?", ["Nucleus", "Chloroplast", "Mitochondrion", "Cell wall"], "Chloroplast", "Chloroplasts contain chlorophyll."),
            tf("Roots take water from the soil for photosynthesis.", True, "Water travels from roots to the leaves."),
        ],
    },
    {
        "key": "bio-human-body", "subject": "biology", "grade": 8, "difficulty": "medium",
        "title": "The circulatory system", "topic": "Human body",
        "keywords": ["heart", "blood", "жүрек", "қан", "сердц", "кров", "human body", "адам денесі", "организм"],
        "questions": [
            mc("What is the main job of the heart?", ["To digest food", "To pump blood", "To make oxygen", "To filter air"], "To pump blood", "The heart is a muscular pump."),
            mc("Which vessels carry blood away from the heart?", ["Veins", "Arteries", "Capillaries", "Nerves"], "Arteries", "Arteries carry blood away; veins bring it back."),
            tf("Blood gets oxygen in the lungs.", True, "Gas exchange happens in the lungs."),
            short("How many chambers does the human heart have?", "4|four", "Two atria and two ventricles."),
            tf("Capillaries are the largest blood vessels.", False, "Capillaries are the smallest; exchange of substances happens there."),
            mc("What do you feel when you measure your pulse?", ["Air in the lungs", "Blood pushed through an artery", "Muscles moving", "Nerves"], "Blood pushed through an artery", "Each heartbeat sends a wave of blood through the arteries."),
        ],
    },
    {
        "key": "hist-silk-road", "subject": "history", "grade": 7, "difficulty": "easy",
        "title": "The Great Silk Road", "topic": "Historical events",
        "keywords": ["silk", "жібек", "шёлк", "шелк", "trade", "сауда"],
        "questions": [
            mc("Which two regions did the Great Silk Road connect?", ["Africa and America", "China and Europe", "India and Australia", "Japan and Brazil"], "China and Europe", "It linked China with Central Asia, the Middle East and Europe."),
            mc("Which city was an important Silk Road centre in Kazakhstan?", ["Otrar", "Paris", "Cairo", "Tokyo"], "Otrar", "Otrar, Taraz and Turkestan were major centres."),
            tf("Only silk was traded on the Silk Road.", False, "Spices, ceramics, paper, horses and many other goods were traded."),
            tf("Ideas and religions also spread along the Silk Road.", True, "It was a route of cultural exchange, not only trade."),
            short("What was the most famous product that gave the road its name?", "silk|chinese silk", "Chinese silk was precious and famous."),
            mc("Where did caravans rest during long journeys?", ["Caravanserais", "Castles", "Ports", "Stadiums"], "Caravanserais", "Caravanserais were roadside inns for traders."),
        ],
    },
    {
        "key": "hist-khanate", "subject": "history", "grade": 8, "difficulty": "medium",
        "title": "The Kazakh Khanate", "topic": "Kazakh Khanate",
        "keywords": ["khanate", "хандық", "ханств", "kazakh", "қазақ"],
        "questions": [
            mc("Around which year was the Kazakh Khanate founded?", ["1065", "1465", "1765", "1865"], "1465", "It is traditionally dated to 1465."),
            mc("Who are considered the founders of the Kazakh Khanate?", ["Abylai and Kenesary", "Kerei and Zhanibek", "Tauke and Kasym", "Ablai and Tole"], "Kerei and Zhanibek", "Kerei and Zhanibek led the move to the Zhetysu region."),
            tf("The Kazakh Khanate was divided into three zhuzes.", True, "The Senior, Middle and Junior zhuzes."),
            short("Which khan is associated with the law code 'Zheti Zhargy'?", "tauke|tauke khan|тәуке|тауке", "Tauke Khan is associated with 'Zheti Zhargy'."),
            tf("The 550th anniversary of the Kazakh Khanate was celebrated in 2015.", True, "1465 + 550 = 2015."),
        ],
    },
    {
        "key": "geo-climate", "subject": "geography", "grade": 7, "difficulty": "easy",
        "title": "Weather and climate", "topic": "Climate",
        "keywords": ["climate", "климат", "weather", "ауа райы", "погод"],
        "questions": [
            mc("What is climate?", ["Weather today", "Average weather over many years", "A strong wind", "The temperature now"], "Average weather over many years", "Climate is the long-term pattern, usually 30+ years."),
            tf("Weather can change within a few hours.", True, "Weather describes short-term conditions."),
            mc("Why is Kazakhstan's climate continental?", ["It is near the equator", "It is far from the oceans", "It is very high", "It is an island"], "It is far from the oceans", "Distance from oceans causes hot summers and cold winters."),
            short("What is the word for rain, snow and hail together?", "precipitation", "All water falling from clouds is precipitation."),
            tf("Temperature usually rises as you climb higher in mountains.", False, "Temperature decreases with altitude."),
            mc("Which is an example of climate, not weather?", ["It is snowing now", "Tomorrow will be windy", "Summers in Turkestan are hot", "It rained yesterday"], "Summers in Turkestan are hot", "It describes a long-term pattern."),
        ],
    },
    {
        "key": "phys-electricity", "subject": "physics", "grade": 8, "difficulty": "medium",
        "title": "Electric current and circuits", "topic": "Electricity",
        "keywords": ["electric", "current", "circuit", "ток", "электр", "тізбек", "цепь", "ohm", "ом"],
        "questions": [
            mc("What is needed for current to flow?", ["An open circuit", "A closed circuit", "Only a lamp", "Only a wire"], "A closed circuit", "Current flows only around a complete loop."),
            mc("In which unit is voltage measured?", ["Ampere", "Ohm", "Volt", "Watt"], "Volt", "Voltage is measured in volts (V)."),
            tf("Resistance makes current larger.", False, "Resistance opposes the current, making it smaller."),
            short("Use Ohm's law: U = 12 V, R = 4 Ω. I = ? (A)", "3|3 a|3a", "I = U / R = 12 / 4 = 3 A."),
            mc("Which device measures current?", ["Voltmeter", "Ammeter", "Thermometer", "Barometer"], "Ammeter", "An ammeter is connected in series."),
            tf("In metals, current is the movement of electrons.", True, "Free electrons carry the charge."),
            mc("What does a switch do in a circuit?", ["Makes electricity", "Opens or closes the circuit", "Measures voltage", "Stores energy"], "Opens or closes the circuit", "It breaks or completes the loop."),
        ],
    },
    {
        "key": "eng-present-simple", "subject": "english", "grade": 5, "difficulty": "easy",
        "title": "Present Simple", "topic": "Basic grammar",
        "keywords": ["present simple", "grammar", "грамматика", "english", "ағылшын", "английск"],
        "questions": [
            mc("She ___ football every Sunday.", ["play", "plays", "playing", "is play"], "plays", "With he/she/it add -s."),
            mc("___ you like music?", ["Does", "Do", "Is", "Are"], "Do", "Use Do with I/you/we/they."),
            tf("\"He don't like tea\" is correct.", False, "With he/she/it use doesn't: He doesn't like tea."),
            short("Make negative: I swim. → I ___ swim.", "don't|do not", "Negative with I: don't + verb."),
            mc("Which sentence is a fact?", ["I am eating now", "Water boils at 100 °C", "Look!", "I will go"], "Water boils at 100 °C", "General truths use Present Simple."),
            tf("We add -es to 'watch' with he/she/it: he watches.", True, "Verbs ending in -ch, -sh, -s, -x, -o take -es."),
            short("Write the he/she form of 'study'.", "studies", "Consonant + y → -ies."),
        ],
    },
]


# ---------------------------------------------------------------- Kazakh / Russian quizzes
QUIZZES += [
    {
        "key": "inf-algorithms-kk", "lang": "kk", "subject": "informatics", "grade": 6, "difficulty": "easy",
        "title": "Алгоритм және оның қасиеттері", "topic": "Алгоритмдер",
        "keywords": ["algorithm", "алгоритм"],
        "questions": [
            mc("Алгоритм дегеніміз не?", ["Компьютердің түрі", "Есепті шешетін нақты қадамдар тізбегі", "Бағдарламалау тілі", "Сурет"], "Есепті шешетін нақты қадамдар тізбегі", "Алгоритм — реттелген нақты нұсқаулар."),
            tf("Алгоритм шектеулі қадамнан кейін аяқталуы керек.", True, "Бұл қасиет нәтижелілік (шектілік) деп аталады."),
            mc("Күнделікті алгоритмге ең жақсы мысал қайсы?", ["Түс", "Тамақ рецепті", "Түс (бояу)", "Ән атауы"], "Тамақ рецепті", "Рецептте нәтижеге апаратын ретті қадамдар бар."),
            tf("«Дәмді бірдеңе пісір» — нақты нұсқау.", False, "Нақты не істеу керегі түсініксіз."),
            mc("Блок-схемада шарт (иә/жоқ) қай фигурамен беріледі?", ["Тіктөртбұрыш", "Сопақ", "Ромб", "Шеңбер"], "Ромб", "Шарт ромбпен сызылады, оның екі шығысы болады."),
            short("Бағдарламалау тілінде жазылған алгоритм қалай аталады?", "бағдарлама|программа|program", "Компьютерге арналған алгоритм — бағдарлама."),
        ],
    },
    {
        "key": "math-fractions-kk", "lang": "kk", "subject": "math", "grade": 5, "difficulty": "easy",
        "title": "Жай бөлшектер", "topic": "Бөлшектер",
        "keywords": ["fraction", "бөлшек", "дроб"],
        "questions": [
            mc("3/4 бөлшегінің бөлімі қайсы?", ["3", "4", "7", "1"], "4", "Бөлім — төменгі сан, бүтін неше тең бөлікке бөлінгенін көрсетеді."),
            mc("Пицца 8 тең бөлікке бөлінді, сен 3 бөлігін жедің. Неше бөлігін жедің?", ["3/5", "8/3", "3/8", "5/8"], "3/8", "8 бөліктің 3-еуі = 3/8."),
            tf("1/2 мен 2/4 бірдей мөлшерді көрсетеді.", True, "Екеуі де жартыны көрсетеді — тең бөлшектер."),
            tf("5/6 бөлшегінің алымы — 6.", False, "Алым — жоғарғы сан, яғни 5."),
            mc("Қай бөлшек ең үлкен?", ["1/4", "1/3", "1/2", "1/8"], "1/2", "Алымдары бірдей болса, бөлімі кіші бөлшек үлкен."),
            short("20-ның 1/4 бөлігі неше?", "5", "20-ны 4 тең бөлікке бөлсек, әр бөлікте 5."),
        ],
    },
    {
        "key": "bio-photosynthesis-ru", "lang": "ru", "subject": "biology", "grade": 7, "difficulty": "medium",
        "title": "Фотосинтез", "topic": "Фотосинтез",
        "keywords": ["photosynthesis", "фотосинтез", "растен"],
        "questions": [
            mc("Какой газ растения поглощают для фотосинтеза?", ["Кислород", "Азот", "Углекислый газ", "Водород"], "Углекислый газ", "Растения поглощают углекислый газ через устьица листьев."),
            mc("Какое вещество улавливает свет?", ["Глюкоза", "Хлорофилл", "Крахмал", "Вода"], "Хлорофилл", "Хлорофилл — зелёный пигмент хлоропластов."),
            tf("При фотосинтезе образуется кислород.", True, "Кислород выделяется в атмосферу."),
            tf("Фотосинтез может идти в полной темноте.", False, "Нужна энергия света."),
            short("Какой сахар образуется при фотосинтезе?", "глюкоза|glucose", "Образуется глюкоза."),
            mc("Где в клетке происходит фотосинтез?", ["Ядро", "Хлоропласт", "Митохондрия", "Клеточная стенка"], "Хлоропласт", "В хлоропластах содержится хлорофилл."),
        ],
    },
]
for _q in QUIZZES:
    _q.setdefault("lang", "en")

QUIZZES_BY_KEY = {q["key"]: q for q in QUIZZES}

SUBJECTS = {
    "math": {"en": "Mathematics", "kk": "Математика", "ru": "Математика"},
    "informatics": {"en": "Informatics", "kk": "Информатика", "ru": "Информатика"},
    "biology": {"en": "Biology", "kk": "Биология", "ru": "Биология"},
    "history": {"en": "History", "kk": "Тарих", "ru": "История"},
    "geography": {"en": "Geography", "kk": "География", "ru": "География"},
    "physics": {"en": "Physics", "kk": "Физика", "ru": "Физика"},
    "english": {"en": "English", "kk": "Ағылшын тілі", "ru": "Английский язык"},
    "chemistry": {"en": "Chemistry", "kk": "Химия", "ru": "Химия"},
    "science": {"en": "Natural Science", "kk": "Жаратылыстану", "ru": "Естествознание"},
}
