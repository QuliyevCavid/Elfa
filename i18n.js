/* ELFA-nın öz tərcümələri (RU/EN): interfeys mətni dərhal dəyişir, Google gözlənilmir.
   Yeni mətn əlavə edəndə aşağıdakı siyahıya "AZ|EN|RU" sətri yazın. */
(function () {
  var lang = null;
  try { lang = localStorage.getItem('elfa_lang'); } catch (e) {}
  if (!lang) { var m = document.cookie.match(/(?:^|;\s*)googtrans=\/az\/(en|ru)/); lang = m && m[1]; }
  if (lang !== 'en' && lang !== 'ru') return;
  var L = lang === 'en' ? 1 : 2;
  var T = `
ELFA — Alış-verişin yeni üzü|ELFA — A new way to shop|ELFA — новый формат покупок
ELFA-DA YENİ MƏHSULLARI KƏŞF ET · SEÇ VƏ SATICI İLƏ BİRBAŞA ƏLAQƏ SAXLA|DISCOVER NEW PRODUCTS ON ELFA · CHOOSE AND CONTACT THE SELLER DIRECTLY|ОТКРОЙТЕ НОВЫЕ ТОВАРЫ В ELFA · ВЫБИРАЙТЕ И СВЯЗЫВАЙТЕСЬ С ПРОДАВЦОМ НАПРЯМУЮ
Bu məhsulu qiymətləndirin|Rate this product|Оцените этот товар
Qiymət vermək üçün daxil olun|Sign in to rate|Войдите, чтобы оценить
Qiymətiniz yadda saxlandı|Your rating is saved|Ваша оценка сохранена
Qiymət göndərilmədi, yenidən daxil olun|Rating not sent, please sign in again|Оценка не отправлена, войдите снова
Çatdırılma var|Delivery available|Есть доставка
Məhsul, marka və ya mağaza axtar...|Search products, brands or stores...|Поиск товара, бренда или магазина...
Axtar|Search|Поиск
Axtarış təklifləri|Search suggestions|Подсказки поиска
Şəhər seç|Choose city|Выбрать город
Bütün şəhərlər|All cities|Все города
Sevimlilər|Favorites|Избранное
Giriş / Qeydiyyat|Log in / Sign up|Вход / Регистрация
Hesabım|My account|Мой аккаунт
Çıxış|Log out|Выйти
Bütün kateqoriyalar|All categories|Все категории
ELFA · YENİ NƏSİL MARKETPLACE|ELFA · NEXT-GENERATION MARKETPLACE|ELFA · МАРКЕТПЛЕЙС НОВОГО ПОКОЛЕНИЯ
Sadəcə baxma.|Don't just look.|Не просто смотрите.
Kəşf et.|Discover.|Исследуйте.
Sevdiyin məhsulu tap, mağazanı seç və satıcı ilə birbaşa əlaqə saxla.|Find the product you love, pick a store and contact the seller directly.|Найдите любимый товар, выберите магазин и свяжитесь с продавцом напрямую.
Məhsulları kəşf et|Explore products|Найти товары
Mağazalara bax|Browse stores|Посмотреть магазины
Satıcı ol|Become a seller|Стать продавцом
Satıcı ilə birbaşa əlaqə|Direct contact with seller|Прямой контакт с продавцом
Mağazaları kəşf et|Discover stores|Откройте магазины
Sevimlilərini yadda saxla|Save your favorites|Сохраняйте избранное
Yoxlanılmış mağazalar|Verified stores|Проверенные магазины
Satıcılar təsdiqdən sonra yayımlanır|Sellers appear after approval|Продавцы публикуются после проверки
Birbaşa əlaqə|Direct contact|Прямая связь
WhatsApp və ya zəng ilə satıcıya yaz|Message or call the seller|Напишите в WhatsApp или позвоните
Şəkil və video|Photos and video|Фото и видео
Məhsulu alıb-almamış yaxından gör|See the product up close before buying|Рассмотрите товар перед покупкой
Endirimlər|Sales|Скидки
Qiyməti düşən məhsullar bir yerdə|Reduced prices in one place|Все уценённые товары в одном месте
Son baxdığınız məhsullar|Recently viewed|Недавно просмотренные
Qaldığınız yerdən davam edin|Continue where you left off|Продолжите с того места, где остановились
Təmizlə|Clear|Очистить
İzlədiyin mağazalar|Stores you follow|Ваши подписки
Sevdiyin sahibkarlar bir yerdə|Your favorite sellers in one place|Любимые продавцы в одном месте
Kateqoriyalar|Categories|Категории
Hamısına bax|View all|Смотреть все
Seçilmiş mağazalar|Featured stores|Избранные магазины
ELFA-da təsdiqlənmiş mağazaların məhsulları|Products from verified stores on ELFA|Товары проверенных магазинов ELFA
Bütün mağazalar|All stores|Все магазины
Əvvəlki|Previous|Назад
Yüklənir...|Loading...|Загрузка...
Növbəti|Next|Далее
Seçdiyimiz məhsullar|Our picks|Наш выбор
Ən çox bəyənilən və seçilən məhsullar|Most liked and chosen products|Самые популярные товары
Bütün məhsullar|All products|Все товары
Endirimdə olanlar|On sale|Товары со скидкой
Qiyməti düşən məhsulları qaçırma|Don't miss the price drops|Не пропустите снижение цен
Yeni məhsullar|New arrivals|Новинки
ELFA-ya ən son əlavə olunanlar|Latest additions to ELFA|Последние поступления в ELFA
Yeni kolleksiya|New collection|Новая коллекция
Ən son trend məhsullar indi ELFA-da kəşf et.|Discover the latest trends on ELFA.|Откройте для себя новинки и тренды в ELFA.
Kolleksiyanı gör|View collection|Смотреть коллекцию
Seçdiyin brendlər bir yerdə|Your brands in one place|Ваши бренды в одном месте
Sevdiyin brendlərin məhsulları indi ELFA-da.|Products from your favorite brands are on ELFA.|Товары любимых брендов теперь в ELFA.
Brendlərə bax|View brands|Смотреть бренды
Sevdiyin sahibkarlar və brendləri izləməyə başla.|Start following your favorite sellers and brands.|Подписывайтесь на любимых продавцов и бренды.
SATICILAR ÜÇÜN|FOR SELLERS|ДЛЯ ПРОДАВЦОВ
Mağazanı aç, məhsullarını minlərlə alıcıya göstər.|Open a store and show your products to thousands of buyers.|Откройте магазин и покажите товары тысячам покупателей.
Alıcılar sənə birbaşa WhatsApp və ya zəng ilə yazsın. Məhsullarını şəkil və video ilə təqdim et.|Let buyers message or call you directly. Present your products with photos and video.|Пусть покупатели пишут или звонят вам напрямую. Показывайте товары на фото и видео.
Filtrlər|Filters|Фильтры
Kateqoriya|Category|Категория
Marka|Brand|Бренд
Cinsiyyət|Gender|Пол
Yaş aralığı|Age range|Возраст
Ölçü|Size|Размер
Rəng|Color|Цвет
Boyut|Dimensions|Габариты
Material|Material|Материал
Qiymət (AZN)|Price (AZN)|Цена (AZN)
Min|Min|Мин
Max|Max|Макс
Tövsiyə olunan sıralama|Recommended|Рекомендуемые
Sıralama|Sort|Сортировка
Daha çox göstər|Show more|Показать ещё
Daha az göstər|Show less|Свернуть
Alış-verişin yeni üzü.|A new way to shop.|Новый формат покупок.
Haqqımızda|About us|О нас
Yardım|Help|Помощь
Əlaqə|Contact|Контакты
Məxfilik siyasəti|Privacy policy|Политика конфиденциальности
Tətbiqi yüklə|Get the app|Установить приложение
ELFA — Daha rahat, daha sərfəli alış-veriş!|ELFA — easier, better-value shopping!|ELFA — удобные и выгодные покупки!
Bağla|Close|Закрыть
Yuxarı|Back to top|Наверх
Ana səhifə|Home|Главная
Server xətası|Server error|Ошибка сервера
Axtarış|Search|Поиск
Kateqoriya seç|Choose category|Выберите категорию
Qadın|Women|Женщинам
Kişi|Men|Мужчинам
Ana & Uşaq|Mom & Kids|Мама и дети
Ev & Yaşayış|Home & Living|Дом и быт
Kosmetika|Cosmetics|Косметика
Elektronika|Electronics|Электроника
Digər|Other|Другое
Hamısı|All|Все
seçildi|selected|выбрано
Seçim yoxdur|No options|Нет вариантов
Ayaqqabı|Shoes|Обувь
Geyim|Clothing|Одежда
Qız|Girl|Девочка
Oğlan|Boy|Мальчик
Seçimlər yüklənmədi|Options failed to load|Не удалось загрузить варианты
Satıcıya yaz|Message seller|Написать продавцу
Stokda yoxdur|Out of stock|Нет в наличии
Seçilmiş|Featured|Избранное
Bu seçimlərə uyğun məhsul tapılmadı.|No products match these filters.|Нет товаров по этим фильтрам.
Filtrləri dəyişin.|Try changing the filters.|Измените фильтры.
Hələ məhsul yoxdur. Satıcılar təsdiqləndikdən sonra məhsullar burada görünəcək.|No products yet. They will appear once sellers are approved.|Пока нет товаров. Они появятся после проверки продавцов.
Məhsulları yükləmək mümkün olmadı. Bir az sonra yenidən cəhd edin.|Could not load products. Please try again shortly.|Не удалось загрузить товары. Попробуйте чуть позже.
Paltar|Clothes|Одежда
Köynək|Shirt|Рубашка
Cins şalvar|Jeans|Джинсы
Gödəkçə|Jacket|Куртка
Ətək|Skirt|Юбка
Şort|Shorts|Шорты
Sviter|Sweater|Свитер
Çanta|Bag|Сумка
Çiyin çantası|Shoulder bag|Сумка через плечо
Sırt çantası|Backpack|Рюкзак
Pulqabı|Wallet|Кошелёк
Səyahət çantası|Travel bag|Дорожная сумка
Noutbuk çantası|Laptop bag|Сумка для ноутбука
Hündürdaban ayaqqabı|High heels|Туфли на каблуке
İdman ayaqqabısı|Sneakers|Кроссовки
Gündəlik ayaqqabı|Casual shoes|Повседневная обувь
Babet|Flats|Балетки
Bot|Ankle boots|Ботинки
Çəkmə|Boots|Сапоги
Sandalet|Sandals|Сандалии
İç geyim|Underwear|Нижнее бельё
Pijama|Pyjamas|Пижама
Gecə geyimi|Nightwear|Ночная одежда
Alt paltarı|Lingerie|Бельё
Corab|Socks|Носки
Korset|Corset|Корсет
Kombinezon|Jumpsuit|Комбинезон
Aksesuar|Accessories|Аксессуары
Kəmər|Belt|Ремень
Şərf|Scarf|Шарф
Saç aksesuarları|Hair accessories|Аксессуары для волос
Bəzək əşyaları|Jewellery|Украшения
Saat|Watch|Часы
Eynək|Glasses|Очки
Makiyaj|Makeup|Макияж
Dəriyə qulluq|Skin care|Уход за кожей
Saç baxımı|Hair care|Уход за волосами
Dırnaq qulluğu|Nail care|Уход за ногтями
Ətir|Perfume|Парфюм
Parfum seti|Perfume set|Парфюмерный набор
Şalvar|Trousers|Брюки
Kostyum|Suit|Костюм
İdman geyimi|Sportswear|Спортивная одежда
Klassik ayaqqabı|Dress shoes|Классические туфли
Təraş vasitələri|Shaving|Средства для бритья
Dezodorant|Deodorant|Дезодорант
Körpə|Baby|Малыши
Bədən|Bodysuit|Боди
Tulum|Romper|Ползунки
Bələk|Swaddle|Пелёнки
Qidalanma vasitələri|Feeding|Кормление
Uşaq arabası|Stroller|Коляска
Gigiyena|Hygiene|Гигиена
Uşaq geyimi|Kids' clothing|Детская одежда
Oyuncaq|Toys|Игрушки
Konstruktor|Building sets|Конструктор
Kukla|Dolls|Куклы
Təhsil oyuncaqları|Educational toys|Развивающие игрушки
Yumşaq oyuncaqlar|Soft toys|Мягкие игрушки
Ana|Mom|Маме
Hamilə geyimi|Maternity wear|Одежда для беременных
Əmizdirmə vasitələri|Nursing|Для кормления грудью
Ana çantası|Diaper bag|Сумка для мамы
Mətbəx|Kitchen|Кухня
Çaydan|Kettle|Чайник
Mətbəx alətləri|Kitchen tools|Кухонные принадлежности
Saxlama qabları|Storage containers|Контейнеры
Məişət texnikası|Appliances|Бытовая техника
Ev tekstili|Home textiles|Домашний текстиль
Yataq dəsti|Bedding set|Постельное бельё
Yorğan|Blanket|Одеяло
Xalça|Carpet|Ковёр
Pərdə|Curtains|Шторы
Dəsmal|Towel|Полотенце
Yastıq|Pillow|Подушка
Dekor|Decor|Декор
Vaza|Vase|Ваза
Şam|Candle|Свеча
Çərçivə|Frame|Рамка
Güzgü|Mirror|Зеркало
Divar dekoru|Wall decor|Настенный декор
Təmizlik|Cleaning|Уборка
Təmizlik vasitələri|Cleaning supplies|Чистящие средства
Səbət|Basket|Корзина
Süpürgə|Broom|Веник
Mop|Mop|Швабра
Qadın ətri|Women's perfume|Женский парфюм
Kişi ətri|Men's perfume|Мужской парфюм
Uniseks ətir|Unisex perfume|Унисекс парфюм
Göz makiyajı|Eye makeup|Макияж глаз
Dodaq boyası|Lipstick|Помада
Pudra|Powder|Пудра
Tonal krem|Foundation|Тональный крем
Tuş|Mascara|Тушь
Krem|Cream|Крем
Maska|Mask|Маска
Serum|Serum|Сыворотка
Günəşdən qoruyucu|Sunscreen|Солнцезащита
Təmizləyici vasitələr|Cleansers|Очищающие средства
Şampun|Shampoo|Шампунь
Saç yağı|Hair oil|Масло для волос
Saç maskası|Hair mask|Маска для волос
Fen|Hair dryer|Фен
Saç düzləşdirici|Hair straightener|Выпрямитель
Telefon|Phone|Телефон
Smartfon|Smartphone|Смартфон
Qoruyucu şüşə|Screen protector|Защитное стекло
Telefon qabı|Phone case|Чехол
Adapter|Adapter|Адаптер
Powerbank|Power bank|Пауэрбанк
Kabel|Cable|Кабель
Kompüter|Computer|Компьютер
Noutbuk|Laptop|Ноутбук
Klaviatura|Keyboard|Клавиатура
Siçan|Mouse|Мышь
Monitor|Monitor|Монитор
Planşet|Tablet|Планшет
Audio|Audio|Аудио
Qulaqlıq|Headphones|Наушники
Dinamik|Speaker|Колонка
Bluetooth qulaqlıq|Bluetooth headphones|Bluetooth-наушники
Mikrofon|Microphone|Микрофон
Ağıllı cihazlar|Smart devices|Умные устройства
Ağıllı saat|Smartwatch|Смарт-часы
Ağıllı qolbaq|Fitness band|Фитнес-браслет
Ağıllı ev cihazları|Smart home|Умный дом
Digər məhsullar|Other products|Другие товары
Hamısını gör|View all|Смотреть все
Sevimlilərdən çıxarıldı|Removed from favorites|Удалено из избранного
Sevimlilərə əlavə olundu|Added to favorites|Добавлено в избранное
Hesabdan çıxıldı|Logged out|Вы вышли из аккаунта
Ağstafa|Aghstafa|Акстафа
Bakı|Baku|Баку
Bakı şəhəri|Baku|Баку
Bərdə|Barda|Барда
Biləsuvar|Bilasuvar|Билясувар
Cəlilabad|Jalilabad|Джалилабад
Gəncə|Ganja|Гянджа
Göyçay|Goychay|Гёйчай
Xaçmaz|Khachmaz|Хачмаз
Xırdalan|Khirdalan|Хырдалан
Lənkəran|Lankaran|Ленкорань
Masallı|Masalli|Масаллы
Mingəçevir|Mingachevir|Мингечевир
Naxçıvan|Nakhchivan|Нахчыван
Qəbələ|Gabala|Габала
Quba|Guba|Губа
Qusar|Gusar|Гусар
Salyan|Salyan|Сальяны
Sumqayıt|Sumgait|Сумгайыт
Şamaxı|Shamakhi|Шамахы
Şəki|Sheki|Шеки
Şirvan|Shirvan|Ширван
Tovuz|Tovuz|Товуз
Yevlax|Yevlakh|Евлах
Zaqatala|Zagatala|Загатала
Geri|Back|Назад
Sevimlilərdədir|In favorites|В избранном
Sevimlilərə əlavə et|Add to favorites|В избранное
Satıcıya yaz (WhatsApp)|Message seller (WhatsApp)|Написать продавцу (WhatsApp)
Satıcının əlaqə məlumatı əlavə olunmayıb.|The seller has not added contact details.|Продавец не добавил контакты.
Məhsul tapılmadı.|Product not found.|Товар не найден.
Video|Video|Видео
Şəkil|Photo|Фото
Mağazaya bax|Visit store|В магазин
Paylaş|Share|Поделиться
məhsul|products|товаров
Mağazaları yükləmək mümkün olmadı.|Could not load stores.|Не удалось загрузить магазины.
Hələ təsdiqlənmiş mağaza yoxdur.|No verified stores yet.|Пока нет проверенных магазинов.
Bu mağazada hələ məhsul yoxdur.|This store has no products yet.|В этом магазине пока нет товаров.
Mağaza tapılmadı və ya yüklənmədi.|Store not found or failed to load.|Магазин не найден или не загрузился.
Hələ sevimli məhsulunuz yoxdur. ♡ düyməsinə basın.|No favorites yet. Tap the ♡ button.|Пока нет избранного. Нажмите ♡.
Bəzi məhsullar yüklənmədi (şəbəkə xətası). Bir az sonra yenidən açın.|Some products failed to load. Reopen shortly.|Часть товаров не загрузилась. Откройте чуть позже.
Ən aşağı qiymət|Lowest price|Сначала дешёвые
Ən yüksək qiymət|Highest price|Сначала дорогие
Ən yenilər|Newest|Сначала новые
Ən böyük endirim|Biggest discount|Наибольшая скидка
Ən yüksək reytinq|Top rated|Высокий рейтинг
Bu kateqoriyadan seçilmişlər|Picks from this category|Избранное из этой категории
Bu mağazanın digər məhsulları|More from this store|Другие товары магазина
Bütün məhsullara bax|View all products|Все товары
Digər mağazalar|Other stores|Другие магазины
Digər mağazalardan oxşar məhsullar|Similar products from other stores|Похожие товары из других магазинов
Bütün oxşar məhsullara bax|View all similar|Все похожие товары
Lacivərd|Navy|Тёмно-синий
Meşə yaşılı|Forest green|Лесной зелёный
Narıncı|Orange|Оранжевый
Parlaq qızılı|Bright gold|Яркое золото
Metal qızıl|Metallic gold|Металлик золото
Nanə-firuzəyi|Mint turquoise|Мятно-бирюзовый
Qara|Black|Чёрный
Ağ|White|Белый
Qırmızı|Red|Красный
Mavi|Blue|Синий
Yaşıl|Green|Зелёный
Sarı|Yellow|Жёлтый
Çəhrayı|Pink|Розовый
Boz|Grey|Серый
Qəhvəyi|Brown|Коричневый
Bej|Beige|Бежевый
Rəngarəng|Multicolor|Разноцветный
Rəng:|Color:|Цвет:
Ölçü:|Size:|Размер:
seçin|select|выберите
Bu rəngdə yoxdur|Not available in this color|Нет в этом цвете
Son axtarışlar|Recent searches|Недавние запросы
Populyar axtarışlar|Popular searches|Популярные запросы
Mağaza|Store|Магазин
Uyğun təklif tapılmadı. Enter basıb axtarın.|No suggestions. Press Enter to search.|Нет подсказок. Нажмите Enter для поиска.
Məhsul tapılmadı|Product not found|Товар не найден
Endirimdə|On sale|Со скидкой
ELFA məhsulu|ELFA product|Товар ELFA
ELFA mağazası|ELFA store|Магазин ELFA
Link kopyalandı|Link copied|Ссылка скопирована
Linki kopyalayın:|Copy the link:|Скопируйте ссылку:
İzlənilir|Following|Вы подписаны
+ İzlə|+ Follow|+ Подписаться
İzləmə dayandırıldı|Unfollowed|Вы отписались
Mağaza izlənilir|Following store|Вы подписались
Yol|Breadcrumb|Навигация
Zəng et|Call|Позвонить
Satıcı ilə birbaşa|Direct with seller|Напрямую с продавцом
Paylaş düyməsinə toxun, sonra "Ana ekrana əlavə et" seç|Tap Share, then "Add to Home Screen"|Нажмите «Поделиться», затем «На экран Домой»
`;
  var D = Object.create(null);
  T.split('\n').forEach(function (l) { var p = l.split('|'); if (p.length === 3) D[p[0]] = p[L]; });
  var en = L === 1;
  var RULES = [
    [/^Son (\d+) ədəd$/, function (m) { return en ? 'Only ' + m[1] + ' left' : 'Осталось ' + m[1] + ' шт.'; }],
    [/^Stokda var • (\d+) ədəd$/, function (m) { return (en ? 'In stock • ' : 'В наличии • ') + m[1] + (en ? ' pcs' : ' шт.'); }],
    [/^(\d+) ədəd$/, function (m) { return m[1] + (en ? ' pcs' : ' шт.'); }],
    [/^(\d+) məhsul$/, function (m) { return (en ? 'Products: ' : 'Товаров: ') + m[1]; }],
    [/^Məhsullar \((\d+)\)$/, function (m) { return (en ? 'Products (' : 'Товары (') + m[1] + ')'; }],
    [/^“(.*)” üzrə bütün nəticələr$/, function (m) { return (en ? 'All results for “' : 'Все результаты по запросу «') + m[1] + (en ? '”' : '»'); }],
    [/^Yaş: (.+)$/, function (m) { return (en ? 'Age: ' : 'Возраст: ') + m[1]; }]
  ];
  function tr(s) {
    var t = s.replace(/\s+/g, ' ').trim();
    if (!t) return null;
    var r = D[t];
    if (r === undefined) {
      var p = t.match(/^([✓♡★▶←+\s]*)([\s\S]*?)(\s*[→›↓↑:(]*)$/);
      if (p && p[2] !== t && D[p[2]] !== undefined) r = p[1] + D[p[2]] + p[3];
    }
    if (r === undefined) for (var i = 0; i < RULES.length; i++) { var m = t.match(RULES[i][0]); if (m) { r = RULES[i][1](m); break; } }
    if (r === undefined) return null;
    return s.match(/^\s*/)[0] + r + s.match(/\s*$/)[0];
  }
  var SKIP = /^(SCRIPT|STYLE|TEXTAREA)$/;
  /* Google öz tərcüməmizə və brend adına toxunmasın */
  function lock(el) { if (el && el.setAttribute && el.getAttribute('translate') !== 'no') { el.setAttribute('translate', 'no'); el.classList.add('notranslate'); } }
  function text(n) {
    var el = n.parentNode;
    if (!el || SKIP.test(el.nodeName)) return;
    if (n.nodeValue.trim() === 'ELFA') { lock(el); return; }
    var r = tr(n.nodeValue);
    if (r === null || r === n.nodeValue) return;
    /* value-su olmayan <option> filtrdə AZ dəyərini saxlasın */
    if (el.nodeName === 'OPTION' && !el.hasAttribute('value')) el.setAttribute('value', n.nodeValue.trim());
    n.nodeValue = r; lock(el);
  }
  var ATTRS = ['placeholder', 'aria-label', 'title'];
  function attrs(el) {
    ATTRS.forEach(function (a) {
      var v = el.getAttribute(a);
      if (v) { var r = tr(v); if (r !== null && r !== v) el.setAttribute(a, r); }
    });
  }
  function walk(n) {
    if (n.nodeType === 3) return text(n);
    if (n.nodeType !== 1 || SKIP.test(n.nodeName)) return;
    attrs(n);
    for (var c = n.firstChild; c; c = c.nextSibling) walk(c);
  }
  new MutationObserver(function (list) {
    list.forEach(function (m) {
      if (m.type === 'characterData') text(m.target);
      else if (m.type === 'attributes') attrs(m.target);
      else m.addedNodes.forEach(walk);
    });
  }).observe(document.documentElement, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  walk(document.documentElement);
})();
