// Язык интерфейса: русский (по умолчанию в разметке) и английский. Ключ словаря — русский текст.
(function () {
  const EN = {
    // --- приложение
    "Обновить": "Update", "Закрыть": "Close", "состояние связи": "connection status", "Поддержать": "Support", "Настройки": "Settings",
    "тикер или пара: sol, xrp/btc": "ticker or pair: sol, xrp/btc", "Монеты": "Coins", "Добавить": "Add", "Вид": "View",
    "Показывать": "Display", "Карточки": "Cards", "Плоская полоса": "Flat strip", "Источник курсов": "Rate source",
    "Обновлять каждые": "Refresh every", "1 сек": "1 sec", "2 сек": "2 sec", "3 сек": "3 sec", "5 сек": "5 sec", "15 сек": "15 sec", "1 мин": "1 min",
    "Индекс страха и жадности": "Fear & Greed index", "Тема": "Theme", "Язык": "Language", "Авто": "Auto",
    "Неон": "Neon", "Киберпанк": "Cyberpunk", "Матрица": "Matrix", "Лёд": "Ice", "Серый": "Gray",
    "Плавающее окно": "Floating window",
    "Окно поверх других приложений: двигайте пальцем. Окно: тяните за уголок ◢ — размер окна и курсов вместе. Полоска: нижняя планка ▬ тянет высоту и размер курсов, правый край ⋮ — ширину; что не влезло, скрывается. Двойное касание — окно/полоска, долгое — открыть приложение.":
      "A window on top of other apps: drag it with your finger. Window: drag the ◢ corner to resize the window and the rates together. Strip: the ▬ bar at the bottom changes height and text size, the ⋮ edge changes width; whatever does not fit is hidden. Double tap switches window/strip, long press opens the app.",
    "Включить окно": "Turn on the window", "Прозрачность фона": "Background transparency", "Размер текста в окне": "Text size in window",
    "Размер текста в полоске": "Text size in strip", "Окно": "Window", "Полоска": "Strip", "Строк в полоске": "Strip lines",
    "Приложение": "App", "Версия": "Version", "Проверить обновления": "Check for updates",
    "💬 Написать автору": "💬 Contact the author", "Политика конфиденциальности": "Privacy policy",
    "Чтобы добавить на главный экран: меню Chrome ⋮ → «Установить приложение» (или «Добавить на гл. экран»).":
      "To add to the home screen: Chrome menu ⋮ → “Install app” (or “Add to Home screen”).",
    "Кр. страх": "Ext. fear", "Страх": "Fear", "Нейтрально": "Neutral", "Жадность": "Greed", "Кр. жадность": "Ext. greed",
    "в {0}": "in {0}", "нет пары": "no pair",
    "Нет связи с биржей — показаны последние данные": "No connection to the exchange — showing the last data",
    "Убрать {0}": "Remove {0}", "Введите тикер, например sol или xrp/btc": "Enter a ticker, e.g. sol or xrp/btc",
    "Уже в списке": "Already in the list", "Не больше {0} монет": "No more than {0} coins", "Проверяю…": "Checking…",
    "Такой пары нет на бирже {0}": "This pair is not on {0}", "Добавлено: {0}": "Added: {0}",
    "Нужно разрешение «Поверх других приложений».": "Permission “Display over other apps” is required.",
    "Откроется экран настроек: включите «Разрешить отображение поверх других приложений» для Crypto Widget и вернитесь сюда.":
      "The settings screen will open: turn on “Allow display over other apps” for Crypto Widget and come back here.",
    "♥ Поддержать автора": "♥ Support the author", "Копировать": "Copy", "Скопировано ✓": "Copied ✓",
    "Выделите и скопируйте вручную": "Select and copy manually", "Вышла версия {0}": "Version {0} is out",
    "Доступна новая версия приложения": "A new version of the app is available",
    "У вас последняя версия ({0})": "You have the latest version ({0})", "Не удалось проверить обновления": "Could not check for updates",
    // --- страница скачивания
    "Crypto Widget — виджет курсов криптовалют для Windows и Android, скачать бесплатно": "Crypto Widget — crypto rates widget for Windows and Android, free download",
    "Программа-виджет: окно или тонкая полоса поверх экрана.": "A widget program: a window or a thin strip on top of the screen.",
    "Скачать CryptoWidget.exe": "Download CryptoWidget.exe",
    "Если Windows пишет «Система Windows защитила ваш компьютер» — нажмите «Подробнее» → «Выполнить в любом случае». Программа не подписана платным сертификатом, поэтому предупреждение появляется у всех новых программ.":
      "If Windows says “Windows protected your PC”, click “More info” → “Run anyway”. The program is not signed with a paid certificate, so this warning appears for every new program.",
    "Приложение с виджетом для рабочего стола.": "An app with a home screen widget.", "Скачать CryptoWidget.apk": "Download CryptoWidget.apk",
    "Откройте скачанный файл.": "Open the downloaded file.",
    "Разрешите установку из этого источника, если телефон спросит.": "Allow installation from this source if your phone asks.",
    "Чтобы добавить виджет: долгое нажатие на рабочем столе → «Виджеты» → Crypto Widget.": "To add the widget: long-press the home screen → “Widgets” → Crypto Widget.",
    "Виджет на рабочем столе обновляется примерно раз в 30 минут (ограничение Android); нажмите на его заголовок — обновится сразу. Внутри приложения цены идут в реальном времени.":
      "The home screen widget refreshes about every 30 minutes (an Android limit); tap its title to refresh at once. Inside the app, prices update in real time.",
    "Телефон без установки": "Phone without installing", "Откройте в браузере телефона и добавьте на главный экран.": "Open it in your phone browser and add it to the home screen.",
    "Открыть веб-версию": "Open the web version", "Что умеет виджет": "What the widget does",
    "Курсы выбранных монет и пар (например XRP/BTC) в реальном времени, изменение за 24 часа.": "Rates of the coins and pairs you choose (e.g. XRP/BTC) in real time, with the 24-hour change.",
    "Индекс страха и жадности цветной цифрой: красный — страх, зелёный — жадность.": "Fear & Greed index as a colored number: red — fear, green — greed.",
    "Плоская полоса сверху или снизу экрана, которая не мешает работать; прозрачность и размер настраиваются.": "A flat strip at the top or bottom of the screen that stays out of the way; transparency and size are adjustable.",
    "Источник курсов на выбор: Binance, Bybit, OKX, KuCoin, Gate.io, Bitget.": "Choose the rate source: Binance, Bybit, OKX, KuCoin, Gate.io, Bitget.",
    "Бесплатно, без регистрации. Виджет только показывает данные и не даёт торговых советов.": "Free, no sign-up. The widget only shows data and gives no trading advice.",
    // --- политика конфиденциальности
    "Политика конфиденциальности — Crypto Widget": "Privacy policy — Crypto Widget",
    "Приложение «Crypto Widget» (далее — Приложение). Дата редакции: 8 декабря 2026.": "The “Crypto Widget” app (the “App”). Last updated: December 8, 2026.",
    "1. Какие данные мы собираем": "1. What data we collect",
    "Мы не собираем, не храним на своих серверах и не передаём третьим лицам никакие персональные данные. В Приложении нет регистрации, учётных записей, рекламы и аналитики.":
      "We do not collect, store on our servers or share with third parties any personal data. The App has no registration, accounts, ads or analytics.",
    "2. Что хранится на вашем устройстве": "2. What is stored on your device",
    "Только ваши настройки: список выбранных монет, интервал обновления, вид отображения. Они хранятся в памяти самого Приложения на вашем устройстве и удаляются вместе с Приложением или при очистке его данных.":
      "Only your settings: the list of chosen coins, the refresh interval and the display mode. They are kept in the App’s own storage on your device and are removed together with the App or when you clear its data.",
    "3. Сетевые запросы": "3. Network requests",
    "Для показа курсов Приложение обращается к общедоступным сервисам: биржа Binance (api.binance.com, data-api.binance.vision) — котировки; alternative.me — индекс страха и жадности; сайт автора — проверка наличия новой версии и контактов. Эти запросы не содержат ваших персональных данных, но, как при любом обращении к сайту, сервисы могут видеть технические сведения, такие как IP-адрес. Их обработка регулируется политиками этих сервисов.":
      "To show rates the App contacts public services: the exchange you choose (Binance, Bybit, OKX, KuCoin, Gate.io or Bitget) for quotes; alternative.me for the Fear & Greed index; the author’s site to check for a new version and contacts. These requests contain none of your personal data, but, as with any visit to a website, the services may see technical details such as your IP address. Their handling is governed by those services’ own policies.",
    "4. Разрешения": "4. Permissions",
    "Приложению нужен доступ в интернет и, если вы включите необязательное плавающее окно, разрешение «Поверх других приложений». Оно не запрашивает доступ к контактам, файлам, камере, микрофону и геолокации.":
      "The App needs internet access and, if you turn on the optional floating window, the “Display over other apps” permission. It does not request access to contacts, files, camera, microphone or location.",
    "5. Финансовая информация": "5. Financial information",
    "Приложение только показывает рыночные данные. Оно не является биржей, кошельком или платёжным сервисом, не совершает сделок и не имеет доступа к вашим средствам. Информация в Приложении не является инвестиционной рекомендацией, возможны задержки и неточности данных.":
      "The App only shows market data. It is not an exchange, wallet or payment service, makes no trades and has no access to your funds. Information in the App is not investment advice; data may be delayed or inaccurate.",
    "6. Дети": "6. Children",
    "Приложение не предназначено для детей младше 18 лет, мы сознательно не собираем данные о детях.": "The App is not intended for children under 18 and we knowingly collect no data about children.",
    "7. Связь": "7. Contact",
    "8. Изменения": "8. Changes", "При изменении политики мы обновим эту страницу и дату редакции.": "If the policy changes, we will update this page and the date.",
  };
  const RX = [   // текст с переменной частью
    [/^Курсы криптовалют и индекс страха и жадности — на компьютере и на телефоне\. Версия (.+)\.$/, "Crypto rates and the Fear & Greed index — on your computer and your phone. Version $1."],
    [/^По любым вопросам, включая удаление данных \(их у нас нет, но вы можете спросить\), пишите: $/, "For any questions, including data deletion (we hold none, but you may ask), write to: "],
  ];
  const stored = (() => { try { return localStorage.getItem("cw.lang"); } catch (e) { return null; } })();
  const sys = (navigator.language || "ru").slice(0, 2).toLowerCase();
  const pick = stored === "ru" || stored === "en" ? stored : (["ru", "uk", "be", "kk"].includes(sys) ? "ru" : "en");
  const LANG = pick;
  function tr(s, ...a) {
    let r = LANG === "en" && Object.prototype.hasOwnProperty.call(EN, s) ? EN[s] : s;
    a.forEach((v, i) => { r = r.split("{" + i + "}").join(String(v)); });
    return r;
  }
  function tt(s) {   // для текстовых узлов страницы: словарь, затем шаблоны
    if (Object.prototype.hasOwnProperty.call(EN, s)) return EN[s];
    for (const [re, to] of RX) if (re.test(s)) return s.replace(re, to);
    return null;
  }
  function apply() {
    if (LANG !== "en") return;
    document.documentElement.lang = "en";
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const nodes = []; while (w.nextNode()) nodes.push(w.currentNode);
    nodes.forEach((n) => {
      const p = n.parentNode && n.parentNode.nodeName;
      if (p === "SCRIPT" || p === "STYLE") return;
      const t = n.nodeValue.trim(); if (!t) return;
      const e = tt(t); if (e !== null) n.nodeValue = n.nodeValue.replace(t, e);
    });
    document.querySelectorAll("[placeholder],[aria-label],[title]").forEach((el) => {
      ["placeholder", "aria-label", "title"].forEach((a) => { const v = el.getAttribute(a); if (v && tt(v) !== null) el.setAttribute(a, tt(v)); });
    });
    const dt = tt(document.title); if (dt !== null) document.title = dt;
  }
  function setLang(v) { try { if (v === "auto") localStorage.removeItem("cw.lang"); else localStorage.setItem("cw.lang", v); } catch (e) { /* нет хранилища */ } }
  function switcher() {   // кнопка RU/EN на страницах скачивания и политики
    const a = document.createElement("a");
    a.href = "#"; a.textContent = LANG === "en" ? "RU" : "EN";
    a.style.cssText = "position:fixed;top:10px;right:12px;padding:4px 10px;border:1px solid #888;border-radius:8px;font:600 13px system-ui;text-decoration:none;background:#fff8;color:#333;z-index:9";
    a.onclick = (e) => { e.preventDefault(); setLang(LANG === "en" ? "ru" : "en"); location.reload(); };
    document.body.appendChild(a);
  }
  window.cwTr = tr; window.cwLang = LANG; window.cwSetLang = setLang;
  window.cwStored = stored || "auto";
  document.addEventListener("DOMContentLoaded", () => { apply(); if (document.body.hasAttribute("data-lang-switch")) switcher(); });
})();
