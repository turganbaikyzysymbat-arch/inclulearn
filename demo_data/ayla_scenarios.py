"""Ayla AI demo scenarios.

Every answer below was written in advance for the demonstration. In DEMO MODE
Ayla matches the user's message to a scenario by keywords (rule-based). The UI
labels these replies as prepared demo answers, not live AI output.

Markup: **bold**, '### ' heading, '- ' bullet, '1. ' numbered list, `code`.
"""


def L(en, kk=None, ru=None):
    d = {"en": en}
    if kk:
        d["kk"] = kk
    if ru:
        d["ru"] = ru
    return d


SCENARIOS = [
    {
        "id": "explain-internet",
        "icon": "globe",
        "category": L("Explain a difficult topic", "Күрделі тақырыпты түсіндіру", "Объяснить сложную тему"),
        "question": L("Explain how the Internet works in simple words.",
                      "Интернет қалай жұмыс істейтінін қарапайым тілмен түсіндірші.",
                      "Объясни простыми словами, как работает интернет."),
        "intent": ["internet", "интернет", "how does the web", "сайт қалай", "как работает сайт"],
        "topic": ["network", "желі", "сеть", "website", "router", "роутер"],
        "response": L(
            "### The Internet in simple words\n"
            "Imagine the Internet as a **giant postal service for computers**.\n\n"
            "1. **Your device writes a letter.** When you open a website, your phone sends a small request: \"Please send me this page.\"\n"
            "2. **The letter gets an address.** Every device online has an **IP address**, like a home address.\n"
            "3. **Routers are post offices.** Your request jumps from router to router until it reaches the right **server** — a powerful computer that stores the website.\n"
            "4. **The page is cut into packets.** The server sends the page back in many small pieces called **packets**. They can travel different roads.\n"
            "5. **Your device puts the puzzle together.** The packets arrive, your browser joins them, and you see the page.\n\n"
            "**Key words:** IP address · router · server · packet · browser\n\n"
            "**Quick check:** Why is a web page cut into small packets instead of being sent as one big piece?",
            "### Интернет қарапайым тілмен\n"
            "Интернетті **компьютерлерге арналған алып пошта** деп елестетіңіз.\n\n"
            "1. **Құрылғыңыз хат жазады.** Сайтты ашқанда телефон «маған осы бетті жібер» деген сұраныс жібереді.\n"
            "2. **Хатқа мекенжай беріледі.** Әр құрылғының **IP-мекенжайы** бар.\n"
            "3. **Маршрутизаторлар — пошта бөлімшелері.** Сұраныс сайт сақталған **серверге** жеткенше бір маршрутизатордан екіншісіне өтеді.\n"
            "4. **Бет пакеттерге бөлінеді.** Сервер бетті шағын **пакеттер** түрінде қайтарады.\n"
            "5. **Құрылғы пазлды жинайды.** Браузер пакеттерді біріктіріп, бетті көрсетеді.\n\n"
            "**Тексер:** Неліктен бет бір бүтін емес, шағын пакеттермен жіберіледі?",
            "### Интернет простыми словами\n"
            "Представьте интернет как **огромную почту для компьютеров**.\n\n"
            "1. **Устройство пишет письмо.** Когда вы открываете сайт, телефон отправляет запрос: «Пришли мне эту страницу».\n"
            "2. **У письма есть адрес.** У каждого устройства есть **IP-адрес**.\n"
            "3. **Маршрутизаторы — почтовые отделения.** Запрос переходит от роутера к роутеру до **сервера**, где хранится сайт.\n"
            "4. **Страница делится на пакеты.** Сервер отправляет её маленькими **пакетами**.\n"
            "5. **Устройство собирает пазл.** Браузер соединяет пакеты, и вы видите страницу.\n\n"
            "**Проверь себя:** Почему страница отправляется маленькими пакетами, а не целиком?",
        ),
        "followups": ["step-python", "quiz-solar", "activities-focus"],
    },
    {
        "id": "simplify-text",
        "icon": "text",
        "category": L("Simplify educational text", "Мәтінді жеңілдету", "Упростить учебный текст"),
        "question": L("Simplify this text for a 5th grader: \"Photosynthesis is the process by which green plants convert light energy into chemical energy.\"",
                      "Мына мәтінді 5-сынып оқушысына жеңілдетіп бер: «Фотосинтез — жасыл өсімдіктердің жарық энергиясын химиялық энергияға айналдыру процесі».",
                      "Упрости текст для 5 класса: «Фотосинтез — процесс превращения зелёными растениями энергии света в химическую энергию»."),
        "intent": ["simplify", "simpler", "жеңілдет", "упрост", "easier text", "оңай", "проще"],
        "topic": ["text", "мәтін", "текст", "grader", "сынып", "класс"],
        "response": L(
            "### Simplified version (grade 5)\n"
            "**Original:** Photosynthesis is the process by which green plants convert light energy into chemical energy.\n\n"
            "**Simplified:** Plants make their own food. They use sunlight to do it. This is called **photosynthesis**.\n\n"
            "### What I changed\n"
            "- Split **one long sentence** into **three short ones**.\n"
            "- Replaced \"convert light energy into chemical energy\" with \"use sunlight to make food\".\n"
            "- Moved the new word **photosynthesis** to the end, after the idea is clear.\n\n"
            "### Tips for simplifying any text\n"
            "1. One idea per sentence (8–12 words).\n"
            "2. Replace abstract words with everyday words.\n"
            "3. Explain the idea first, then give the scientific term.\n"
            "4. Add a picture or an example from real life.\n\n"
            "For full materials, try the **AI Adaptation Studio** — it shows the original and adapted texts side by side.",
        ),
        "followups": ["explain-photosynthesis", "dyslexia-support", "exercises-fractions"],
    },
    {
        "id": "exercises-fractions",
        "icon": "calc",
        "category": L("Generate exercises", "Жаттығулар құрастыру", "Составить упражнения"),
        "question": L("Generate 5 exercises on fractions for grade 5.",
                      "5-сыныпқа бөлшектер бойынша 5 жаттығу құрастыр.",
                      "Составь 5 упражнений на дроби для 5 класса."),
        "intent": ["exercise", "practice task", "tasks", "жаттығу", "тапсырма құрастыр", "упражнен", "задани"],
        "topic": ["fraction", "бөлшек", "дроб"],
        "response": L(
            "### 5 exercises on fractions (grade 5)\n"
            "Ordered from easy to harder.\n\n"
            "1. **Read it.** A pizza is cut into 8 equal slices. You eat 3. What fraction did you eat? *(3/8)*\n"
            "2. **Draw it.** Draw a rectangle, divide it into 4 equal parts and colour 1/4.\n"
            "3. **Compare.** Which is bigger: 1/2 or 1/3? Explain with a drawing. *(1/2)*\n"
            "4. **Find equal fractions.** Fill in the gap: 1/2 = ?/6. *(3/6)*\n"
            "5. **Real life.** A class of 24 students. 1/3 go to the chess club. How many students is that? *(8)*\n\n"
            "### Differentiation\n"
            "- **Support:** give fraction strips or paper circles for exercises 1–3.\n"
            "- **Challenge:** ask students to write their own problem like exercise 5.\n\n"
            "Want these as an interactive quiz? Open the **AI Quiz Generator** and choose *Mathematics → Fractions*.",
        ),
        "followups": ["math-equation", "quiz-solar", "lesson-water-cycle"],
    },
    {
        "id": "math-equation",
        "icon": "calc",
        "category": L("Explain a mathematics problem", "Математикалық есепті түсіндіру", "Объяснить задачу по математике"),
        "question": L("Explain how to solve 3x + 7 = 22.",
                      "3x + 7 = 22 теңдеуін қалай шешеміз?",
                      "Как решить уравнение 3x + 7 = 22?"),
        "intent": ["solve", "equation", "теңдеу", "шеш", "уравнен", "реши"],
        "topic": ["3x", "x =", "math", "математика"],
        "response": L(
            "### Solving 3x + 7 = 22\n"
            "Think of the equation as a **balance scale**: whatever we do to one side, we do to the other.\n\n"
            "1. **Remove the +7.** Subtract 7 from both sides: 3x + 7 − 7 = 22 − 7 → **3x = 15**\n"
            "2. **Remove the ×3.** Divide both sides by 3: 3x ÷ 3 = 15 ÷ 3 → **x = 5**\n"
            "3. **Check.** Put 5 back: 3 · 5 + 7 = 15 + 7 = 22 ✓\n\n"
            "**Rule to remember:** undo operations in the reverse order — first + and −, then × and ÷.\n\n"
            "**Try one yourself:** 4x − 6 = 18 *(answer: x = 6)*",
            "### 3x + 7 = 22 теңдеуін шешу\n"
            "Теңдеуді **таразы** деп елестетіңіз: бір жағына не істесек, екінші жағына да соны істейміз.\n\n"
            "1. **+7-ні алып тастаймыз.** Екі жағынан да 7-ні азайтамыз: **3x = 15**\n"
            "2. **×3-ті алып тастаймыз.** Екі жағын да 3-ке бөлеміз: **x = 5**\n"
            "3. **Тексереміз.** 3 · 5 + 7 = 22 ✓\n\n"
            "**Өзің шешіп көр:** 4x − 6 = 18 *(жауабы: x = 6)*",
            "### Решение 3x + 7 = 22\n"
            "Представьте уравнение как **весы**: что делаем с одной частью, то делаем и с другой.\n\n"
            "1. **Убираем +7.** Вычитаем 7 из обеих частей: **3x = 15**\n"
            "2. **Убираем ×3.** Делим обе части на 3: **x = 5**\n"
            "3. **Проверяем.** 3 · 5 + 7 = 22 ✓\n\n"
            "**Попробуй сам:** 4x − 6 = 18 *(ответ: x = 6)*",
        ),
        "followups": ["exercises-fractions", "step-python", "quiz-solar"],
    },
    {
        "id": "lesson-water-cycle",
        "icon": "lesson",
        "category": L("Help prepare a lesson", "Сабаққа дайындалуға көмек", "Помощь в подготовке урока"),
        "question": L("Help me prepare a 45-minute lesson on the water cycle for grade 6.",
                      "6-сыныпқа су айналымы туралы 45 минуттық сабақ дайындауға көмектес.",
                      "Помоги подготовить 45-минутный урок о круговороте воды для 6 класса."),
        "intent": ["lesson", "сабақ", "урок", "prepare a class", "lesson plan"],
        "topic": ["water cycle", "су айналым", "круговорот", "45"],
        "response": L(
            "### Lesson: The Water Cycle (grade 6, 45 min)\n"
            "**Objective:** students describe evaporation, condensation, precipitation and collection.\n\n"
            "1. **Hook (5 min)** — Show a cold glass with droplets on the outside. Ask: *Where did this water come from?*\n"
            "2. **Explain (10 min)** — Draw the cycle on the board: sun → evaporation → clouds (condensation) → rain/snow (precipitation) → rivers and seas (collection).\n"
            "3. **Model (10 min)** — Groups build a \"water cycle in a bag\": water + blue colouring in a zip bag taped to a sunny window.\n"
            "4. **Practice (12 min)** — Students label a diagram and write one sentence for each stage.\n"
            "5. **Check (5 min)** — Exit ticket: *Put the 4 stages in order and explain one.*\n"
            "6. **Reflect (3 min)** — Thumbs up/down: How well do I understand the cycle?\n\n"
            "### Differentiation\n"
            "- **Support:** word bank with pictures; partially filled diagram.\n"
            "- **Challenge:** explain how the water cycle affects the climate of Kazakhstan.\n\n"
            "**Homework:** observe the weather for 3 days and connect it to one stage of the cycle.\n\n"
            "Want a quiz for this lesson? Open the **Quiz Generator**.",
        ),
        "followups": ["quiz-solar", "activities-focus", "simplify-text"],
    },
    {
        "id": "quiz-solar",
        "icon": "quiz",
        "category": L("Generate a quiz", "Тест құрастыру", "Составить тест"),
        "question": L("Make a short quiz about the Solar System.",
                      "Күн жүйесі туралы қысқа тест құрастыр.",
                      "Составь короткий тест о Солнечной системе."),
        "intent": ["quiz", "test", "тест", "викторин", "сұрақтар құрастыр", "вопросы для"],
        "topic": ["solar", "planet", "күн жүйесі", "ғаламшар", "солнечн", "планет"],
        "response": L(
            "### Quiz: The Solar System (5 questions)\n"
            "1. Which planet is closest to the Sun?\n"
            "   a) Venus  b) **Mercury** ✓  c) Mars\n"
            "2. True or false: The Sun is a star. — **True** ✓\n"
            "3. Which is the largest planet?\n"
            "   a) Saturn  b) Earth  c) **Jupiter** ✓\n"
            "4. True or false: Mars is called the Blue Planet. — **False** ✓ *(it is the Red Planet)*\n"
            "5. Short answer: How many planets are in the Solar System? — **8**\n\n"
            "### Why these questions\n"
            "- Mix of multiple choice, true/false and short answer keeps attention.\n"
            "- Question 4 targets a common mix-up (Earth is the \"Blue Planet\").\n\n"
            "To assign a quiz that students can take and get scored automatically, use the **AI Quiz Generator**.",
        ),
        "followups": ["exercises-fractions", "lesson-water-cycle", "explain-internet"],
    },
    {
        "id": "explain-algorithms",
        "icon": "code",
        "category": L("Explain algorithms", "Алгоритмдерді түсіндіру", "Объяснить алгоритмы"),
        "question": L("What is an algorithm? Give an everyday example.",
                      "Алгоритм дегеніміз не? Күнделікті өмірден мысал келтір.",
                      "Что такое алгоритм? Приведи пример из жизни."),
        "intent": ["algorithm", "алгоритм"],
        "topic": ["flowchart", "блок-схема", "steps", "example"],
        "response": L(
            "### What is an algorithm?\n"
            "An **algorithm** is a set of clear steps that solves a problem. If you follow the steps exactly, you always get the result.\n\n"
            "### Everyday example: making tea\n"
            "1. Boil water.\n"
            "2. Put a tea bag in a cup.\n"
            "3. Pour hot water into the cup.\n"
            "4. Wait 3 minutes.\n"
            "5. Take out the tea bag. **Done!**\n\n"
            "### A good algorithm is…\n"
            "- **Clear** — every step is understood without questions.\n"
            "- **Ordered** — steps go one after another.\n"
            "- **Finite** — it ends.\n"
            "- **Useful for many cases** — it works for every cup of tea, not just one.\n\n"
            "**In Python** the same idea looks like this: `if water_is_hot: pour()`\n\n"
            "**Your turn:** write an algorithm for crossing the road safely.",
            "### Алгоритм дегеніміз не?\n"
            "**Алгоритм** — мәселені шешуге арналған нақты қадамдар тізбегі. Қадамдарды дәл орындасаң, әрқашан нәтижеге жетесің.\n\n"
            "### Мысал: шай демдеу\n"
            "1. Су қайнату.\n"
            "2. Кесеге шай пакетін салу.\n"
            "3. Ыстық су құю.\n"
            "4. 3 минут күту.\n"
            "5. Пакетті алып шығу. **Дайын!**\n\n"
            "### Жақсы алгоритм…\n"
            "- **Нақты** — әр қадам түсінікті.\n"
            "- **Ретті** — қадамдар бірінен кейін бірі орындалады.\n"
            "- **Шектеулі** — міндетті түрде аяқталады.\n"
            "- **Жалпы** — ұқсас көп жағдайға жарайды.\n\n"
            "**Тапсырма:** жолдан қауіпсіз өтудің алгоритмін жаз.",
            "### Что такое алгоритм?\n"
            "**Алгоритм** — это последовательность чётких шагов для решения задачи. Выполняя шаги точно, всегда получаешь результат.\n\n"
            "### Пример: заварить чай\n"
            "1. Вскипятить воду.\n"
            "2. Положить чайный пакетик в чашку.\n"
            "3. Налить горячую воду.\n"
            "4. Подождать 3 минуты.\n"
            "5. Достать пакетик. **Готово!**\n\n"
            "### Хороший алгоритм…\n"
            "- **Понятный** — каждый шаг ясен.\n"
            "- **Упорядоченный** — шаги идут друг за другом.\n"
            "- **Конечный** — он заканчивается.\n"
            "- **Массовый** — подходит для многих похожих задач.\n\n"
            "**Задание:** напиши алгоритм безопасного перехода через дорогу.",
        ),
        "followups": ["step-python", "explain-internet", "quiz-solar"],
    },
    {
        "id": "explain-photosynthesis",
        "icon": "leaf",
        "category": L("Explain biology", "Биологияны түсіндіру", "Объяснить биологию"),
        "question": L("Explain photosynthesis to a 7th grader.",
                      "7-сынып оқушысына фотосинтезді түсіндір.",
                      "Объясни фотосинтез ученику 7 класса."),
        "intent": ["photosynthesis", "фотосинтез"],
        "topic": ["plant", "өсімдік", "растен", "chlorophyll", "biology", "биология"],
        "response": L(
            "### Photosynthesis — how plants make food\n"
            "Plants cannot go to a shop or hunt. They **make their own food** using sunlight.\n\n"
            "**Recipe of a leaf:**\n"
            "- ☀ **Sunlight** — the energy\n"
            "- 💧 **Water** — from the roots\n"
            "- 🌬 **Carbon dioxide** — from the air\n\n"
            "Inside the leaf, the green substance **chlorophyll** catches the light. The plant turns water and carbon dioxide into **glucose (sugar)** and **oxygen**.\n\n"
            "**In one line:** carbon dioxide + water + light → sugar + oxygen\n\n"
            "### Why it matters\n"
            "- The sugar gives the plant energy to grow.\n"
            "- The oxygen goes into the air — **we breathe it**.\n"
            "- Almost all food chains start with photosynthesis.\n\n"
            "**Mini experiment:** cover part of a leaf with foil for 2 days, then compare its colour with the rest.",
            "### Фотосинтез — өсімдік қалай қорек жасайды\n"
            "Өсімдік дүкенге бармайды, аң аулай алмайды. Ол күн сәулесі арқылы **өз қорегін өзі жасайды**.\n\n"
            "**Жапырақтың «рецепті»:**\n"
            "- ☀ **Күн сәулесі** — энергия\n"
            "- 💧 **Су** — тамырдан\n"
            "- 🌬 **Көмірқышқыл газы** — ауадан\n\n"
            "Жапырақтағы жасыл **хлорофилл** жарықты ұстайды. Өсімдік су мен көмірқышқыл газын **глюкоза (қант)** мен **оттегіге** айналдырады.\n\n"
            "**Неге маңызды:** қант өсімдікке энергия береді, ал оттегімен **біз тыныс аламыз**.",
            "### Фотосинтез — как растение создаёт пищу\n"
            "Растение не может пойти в магазин или охотиться. Оно **само делает себе пищу** с помощью солнечного света.\n\n"
            "**«Рецепт» листа:**\n"
            "- ☀ **Свет** — энергия\n"
            "- 💧 **Вода** — из корней\n"
            "- 🌬 **Углекислый газ** — из воздуха\n\n"
            "Зелёный **хлорофилл** в листе улавливает свет. Растение превращает воду и углекислый газ в **глюкозу (сахар)** и **кислород**.\n\n"
            "**Почему это важно:** сахар даёт растению энергию, а кислородом **дышим мы**.",
        ),
        "followups": ["simplify-text", "quiz-solar", "lesson-water-cycle"],
    },
    {
        "id": "step-python",
        "icon": "steps",
        "category": L("Step-by-step instructions", "Қадамдық нұсқаулық", "Пошаговая инструкция"),
        "question": L("Give me step-by-step instructions to write my first Python program.",
                      "Алғашқы Python бағдарламасын жазуға қадамдық нұсқаулық бер.",
                      "Дай пошаговую инструкцию, как написать первую программу на Python."),
        "intent": ["step by step", "step-by-step", "қадамдық", "қадам", "пошаг", "first program", "алғашқы бағдарлам", "первую программ"],
        "topic": ["python", "пайтон", "питон", "code", "код"],
        "response": L(
            "### Your first Python program — step by step\n"
            "1. **Open an editor.** Use IDLE, Thonny, or an online editor such as replit.com.\n"
            "2. **Create a new file** and save it as `hello.py`.\n"
            "3. **Type your first line:** `print(\"Hello, world!\")`\n"
            "4. **Run it** (F5 in IDLE / the ▶ button). You should see: Hello, world!\n"
            "5. **Add a variable:** `name = input(\"What is your name? \")`\n"
            "6. **Use it:** `print(\"Nice to meet you,\", name)`\n"
            "7. **Run again** and type your name.\n\n"
            "### If something goes wrong\n"
            "- **SyntaxError** → check quotes \" \" and brackets ( ).\n"
            "- **NameError** → check that the variable name is spelled the same way.\n\n"
            "**Next challenge:** ask for the user's age and print how old they will be in 10 years.",
        ),
        "followups": ["explain-algorithms", "explain-internet", "activities-focus"],
    },
    {
        "id": "activities-focus",
        "icon": "target",
        "category": L("Recommend learning activities", "Оқу әрекеттерін ұсыну", "Рекомендовать учебные активности"),
        "question": L("Recommend learning activities for a student who struggles to focus.",
                      "Назарын шоғырландыру қиын оқушыға оқу әрекеттерін ұсын.",
                      "Порекомендуй учебные активности для ученика, которому трудно сосредоточиться."),
        "intent": ["recommend", "activities", "activity", "ұсын", "рекоменд", "активност", "focus", "назар", "внимани", "сосредоточ"],
        "topic": ["struggle", "қиын", "трудно", "student", "оқушы", "ученик"],
        "response": L(
            "### Activities for students who find it hard to focus\n"
            "1. **Short work bursts** — 10 minutes of work, 2 minutes of movement. Use a visual timer.\n"
            "2. **One task per card** — give instructions on separate cards instead of a full worksheet.\n"
            "3. **Learning by doing** — building, sorting, drawing or acting out a concept.\n"
            "4. **Choice boards** — let the student pick 2 of 4 activities; choice increases engagement.\n"
            "5. **Checklists** — the student ticks each finished step and sees progress.\n"
            "6. **Movement breaks** — stand-up quiz: stand for *true*, sit for *false*.\n\n"
            "### Classroom set-up\n"
            "- Seat the student away from doors and windows.\n"
            "- Keep the desk clear: only what is needed for the current task.\n"
            "- Agree on a quiet signal (e.g., a card on the desk) for \"I need help\".\n\n"
            "In the **AI Adaptation Studio**, the *Focus Support* option adds key points and a checklist to any material.",
        ),
        "followups": ["dyslexia-support", "lesson-water-cycle", "simplify-text"],
    },
    {
        "id": "dyslexia-support",
        "icon": "book",
        "category": L("Inclusive reading support", "Оқуды қолдау", "Поддержка чтения"),
        "question": L("How can I support a student with dyslexia in reading?",
                      "Дислексиясы бар оқушыны оқуда қалай қолдауға болады?",
                      "Как поддержать ученика с дислексией при чтении?"),
        "intent": ["dyslexia", "дислекси", "reading difficult", "оқуда қиын", "трудности чтения"],
        "topic": ["read", "оқу", "чтени", "support", "қолда", "поддерж"],
        "response": L(
            "### Supporting a student with dyslexia\n"
            "**Make text easier to see**\n"
            "- Use a clear sans-serif font, 14 pt or larger, and extra line spacing.\n"
            "- Avoid long blocks of text: short paragraphs and bullet points.\n"
            "- Use cream or pastel backgrounds instead of bright white if the student prefers.\n\n"
            "**Give more ways to access information**\n"
            "- Offer audio (text-to-speech) alongside the text.\n"
            "- Pre-teach key words with pictures before reading.\n"
            "- Allow answers in different forms: oral, drawing, typing.\n\n"
            "**Adjust time and assessment**\n"
            "- Give extra time and fewer, more focused questions.\n"
            "- Assess understanding of ideas, not spelling, in content subjects.\n\n"
            "IncluLearn helps: use **Audio Support**, **Simplified Language** and **Shorter Text** in the Adaptation Studio, and the **Accessibility** panel (font size, reading font, text-to-speech).\n\n"
            "*Note: this is general educational guidance. Follow the student's individual support plan and specialists' advice.*",
        ),
        "followups": ["activities-focus", "simplify-text", "lesson-water-cycle"],
    },
]

# merge Kazakh/Russian answers and extra keywords
from demo_data.ayla_translations import RESPONSES as _R, EXTRA_KEYWORDS as _K  # noqa: E402
for _s in SCENARIOS:
    if _s["id"] in _R:
        _s["response"].setdefault("kk", _R[_s["id"]][0])
        _s["response"].setdefault("ru", _R[_s["id"]][1])
    if _s["id"] in _K:
        _s["intent"] = list(dict.fromkeys(_s["intent"] + _K[_s["id"]][0]))
        _s["topic"] = list(dict.fromkeys(_s["topic"] + _K[_s["id"]][1]))

SCENARIOS_BY_ID = {s["id"]: s for s in SCENARIOS}
