-- ============================================================
-- ========== MERGED & DEDUPLICATED INSERT SCRIPT =============
-- ============================================================
 
USE resturant_management_system;
SET SQL_SAFE_UPDATES = 0;
 
-- ── CATEGORIES ──────────────────────────────────────────────
INSERT IGNORE INTO Categories (category_name, name_ar, description, description_ar) VALUES
('Main Dishes',  'أطباق رئيسية', 'Hearty authentic Egyptian main courses',              'أطباق مصرية أصيلة وشهية'),
('Appetizers',   'مقبلات',       'Egyptian starters and mezze',                         'مقبلات ومزة مصرية'),
('Desserts',     'حلويات',       'Traditional Egyptian sweets',                         'حلويات مصرية تراثية'),
('Drinks',       'مشروبات',      'Hot and cold traditional Egyptian drinks',             'مشروبات مصرية ساخنة وباردة'),
('Tagines',      'الطواجن',      'Authentic Egyptian clay pot dishes',                  'أطباق فخارية مصرية أصيلة'),
('Side Dishes',  'أطباق جانبية','Egyptian rice, mahshi and vegetable sides',           'أطباق جانبية مصرية من الأرز والمحشي والخضار');
 
-- ── CUSTOMERS ───────────────────────────────────────────────
INSERT IGNORE INTO Customer (Name, phone, Address, username, email, password) VALUES
('Ahmed Hassan',   '01001234567', '5 Tahrir St, Cairo',   'ahmed_h',   'ahmed@mail.com',   '123456789'),
('Nour El-Masry',  '01112345678', '12 Zamalek, Cairo',    'nour_m',    'nour@mail.com',    '12345678'),
('Mohamed Khaled', '01223456789', '8 Heliopolis, Cairo',  'moh_k',     'moh@mail.com',     '1234567'),
('Sara Youssef',   '01334567890', '3 Maadi, Cairo',       'sara_y',    'sara@mail.com',    '123456'),
('Omar Farouk',    '01445678901', '20 Nasr City, Cairo',  'omar_f',    'omar@mail.com',    '12345'),
('Layla Ibrahim',  '01556789012', '7 6th October, Giza',  'layla_i',   'layla@mail.com',   '1234'),
('Kareem Saad',    '01667890123', '15 Dokki, Giza',       'kareem_s',  'kareem@mail.com',  '1111'),
('Dina Mostafa',   '01778901234', '2 Mohandessin, Giza',  'dina_m',    'dina@mail.com',    '2222'),
('Youssef Gamal',  '01889012345', '9 New Cairo',          'youssef_g', 'youssef@mail.com', '4444'),
('Hana Samy',      '01990123456', '1 Sheikh Zayed, Giza', 'hana_s',    'hana@mail.com',    '5555');
 
-- ── RESTAURANT TABLES ────────────────────────────────────────
INSERT IGNORE INTO Restaurant_Table (Capacity, Location, Status, Table_Number, Table_type) VALUES
('2',  'Window Side',    'Available', 'T01', 'Indoor'),
('2',  'Window Side',    'Available', 'T02', 'Indoor'),
('4',  'Main Hall',      'Available', 'T03', 'Indoor'),
('4',  'Main Hall',      'Reserved',  'T04', 'Indoor'),
('4',  'Main Hall',      'Available', 'T05', 'Indoor'),
('6',  'Garden',         'Available', 'T06', 'Outdoor'),
('6',  'Garden',         'Available', 'T07', 'Outdoor'),
('8',  'Private Room A', 'Available', 'T08', 'Vip'),
('8',  'Private Room B', 'Available', 'T09', 'Vip'),
('10', 'VIP Lounge',     'Available', 'T10', 'Vip'),
('2',  'Bar Counter',    'Available', 'T11', 'Bar'),
('2',  'Bar Counter',    'Available', 'T12', 'Bar'),
('4',  'Terrace',        'Available', 'T13', 'Outdoor'),
('4',  'Terrace',        'Available', 'T14', 'Outdoor');
 
-- ── MANAGERS ─────────────────────────────────────────────────
INSERT IGNORE INTO Managers (Name, username, password, role) VALUES
('Khaled Mahmoud', 'khaled_mgr', '1234567', 'General Manager'),
('Rania Taher',    'rania_mgr',  '123456',  'Floor Manager'),
('Hassan Karim',   'hassan_mgr', '12345',   'Kitchen Manager'),
('Mona Ezzat',     'mona_mgr',   '1234',    'Bar Manager');
 
-- ── EMPLOYEES ────────────────────────────────────────────────
INSERT IGNORE INTO Employee (Name, role, National_id, Hire_date, status, salary) VALUES
('Ali Hassan',    'Waiter',    '29001011234', '2022-01-15', 'Active', 3500),
('Fatma Salah',   'Waiter',    '29502021234', '2022-03-10', 'Active', 3500),
('Mostafa Nour',  'Chef',      '28803031234', '2021-06-01', 'Active', 6000),
('Asmaa Kamal',   'Chef',      '29004041234', '2021-09-20', 'Active', 5500),
('Tarek Zaki',    'Cashier',   '29305051234', '2023-01-05', 'Active', 4000),
('Rana Ahmed',    'Host',      '29606061234', '2023-04-15', 'Active', 3800),
('Samir Fouad',   'Cleaner',   '28807071234', '2022-07-01', 'Active', 2500),
('Noha Wael',     'Waiter',    '29008081234', '2023-06-10', 'Active', 3500),
('Ibrahim Sayed', 'Bartender', '29109091234', '2022-11-01', 'Active', 4500),
('Mariam Fathy',  'Chef',      '29210101234', '2023-02-14', 'Active', 5800);
 
-- ── DRIVERS ──────────────────────────────────────────────────
INSERT IGNORE INTO Driver (Driver_Name, Vehicle_Type, Availability_Status) VALUES
('Hossam Reda',   'Motorcycle', 'Available'),
('Walid Nasser',  'Car',        'Busy'),
('Saad El-Sayed', 'Motorcycle', 'Available'),
('Amr Hamdy',     'Car',        'Off Duty');
 
-- ── INGREDIENTS ──────────────────────────────────────────────
INSERT IGNORE INTO Ingredients (ingredient_Name, unit, stock_quantity, min_required_stock) VALUES
('Chicken',         'kg', '25', '5'),
('Beef',            'kg', '20', '5'),
('Lamb',            'kg', '15', '3'),
('Rice',            'kg', '30', '10'),
('Tomato Sauce',    'L',  '10', '2'),
('Onions',          'kg', '10', '3'),
('Garlic',          'kg', '3',  '0.5'),
('Olive Oil',       'L',  '5',  '1'),
('Butter',          'kg', '5',  '1'),
('Molokhia Leaves', 'kg', '8',  '2'),
('Vine Leaves',     'kg', '5',  '1'),
('Zucchini',        'kg', '8',  '2'),
('Eggplant',        'kg', '8',  '2'),
('Okra',            'kg', '6',  '2'),
('Cream',           'L',  '8',  '2'),
('Flour',           'kg', '20', '5'),
('Milk',            'L',  '10', '3'),
('Sugar',           'kg', '10', '3'),
('Vermicelli',      'kg', '5',  '1'),
('Lemon',           'kg', '3',  '1');
 
-- ── MENU ITEMS ───────────────────────────────────────────────
INSERT IGNORE INTO Menu_item (Name, name_ar, Price, category_id, description, description_ar) VALUES
 
-- TAGINES (category 5)
('Tagine Okawi with Onions',   'طاجن عكاوي بالبصل',    135, 5,
 'Slow-cooked Egyptian-style lamb or beef in a clay pot with caramelised onions, tomatoes and warm spices.',
 'لحمة عكاوي مطبوخة على نار هادية في طاجن فخاري مع بصل مكرمل وطماطم وبهارات مصرية أصيلة.'),
 
('Tagine Molokhia',            'طاجن ملوخية',           120, 5,
 'Rich green molokhia slow-simmered in a clay pot with tender chicken or meat and garlic-coriander broth.',
 'ملوخية خضراء كثيفة مطهية ببطء في طاجن فخاري مع دجاج أو لحمة طرية ومرق الثوم والكزبرة.'),
 
('Tagine Bamia with Meat',     'طاجن باميه باللحمة',    125, 5,
 'Tender beef slow-cooked with fresh okra in a rich tomato and garlic sauce inside a clay pot.',
 'لحمة بتلو طرية مطبوخة مع الباميه الطازجة في صلصة طماطم وثوم غنية داخل طاجن فخاري.'),
 
('Tagine Peas with Meat',      'طاجن بسلة باللحمة',     115, 5,
 'Juicy meat pieces braised with green peas and tomato sauce, seasoned with Egyptian seven spices.',
 'قطع لحمة عصيرية مطهية مع البسلة وصلصة الطماطم ومتبلة بالبهارات السبعة المصرية.'),
 
('Tagine Potato with Meat',    'طاجن بطاطس باللحمة',    115, 5,
 'Golden potatoes cooked with beef in a hearty tomato broth, finished with fried onions.',
 'بطاطس ذهبية مطبوخة مع اللحم البتلو في مرق طماطم شهي ومزينة بالبصل المقلي.'),
 
 ('Molokhia with Chicken',           'ملوخية بالفراخ',          110, 1,
 'Silky molokhia cooked with whole chicken, garlic and a fragrant coriander tarka.',
 'ملوخية ناعمة مطبوخة بفراخ كاملة وثوم وقلاية كزبرة عطرية مع خبز عيش بلدي.'),
 
 ('Molokhia with Rabbit',            'ملوخية بالأرانب',        145, 1,
 'Traditional Egyptian molokhia made with fresh rabbit, garlic, coriander and served with rice.',
 'ملوخية مصرية أصيلة مصنوعة بالأرانب الطازجة والثوم والكزبرة وتقدم مع أرز أبيض.'),
 
-- MAIN DISHES (category 1)
 
('Mandi Rice with Lamb',            'رز مندي باللحم',          220, 1,
 'Yemeni-style slow-smoked long-grain rice with tender falling-off-the-bone lamb, served with Hadrami broth and spicy zhoug.',
 'رز مندي يمني حضرمي مطهي بالدخان مع لحمة خروف تتفتت من غير ما تمسكها، يقدم بمرق حضرموت وصلصة الزحاوق.'),
 
('Mandi Rice with Chicken',         'رز مندي بالدجاج',         175, 1,
 'Slow-smoked saffron-scented rice with whole smoked chicken, served with Hadrami-style broth.',
 'رز مندي مدخن برائحة الزعفران مع دجاجة كاملة مدخنة، يقدم مع مرق حضرمي شهي.'),
 
('Haneeth Lamb',                    'لحم الهنيذ',               240, 1,
 'Whole leg of lamb marinated in Yemeni spices and slow-roasted underground-style until fall-apart tender.',
 'كتف خروف كامل متبل بالبهارات اليمنية ومشوي ببطء حتى يتفتت، طريقة تقليدية من حضرموت.'),
 
('Kabsa Rice with Lamb',            'كبسة لحم',                 210, 1,
 'Gulf-style spiced rice cooked with lamb, dried lemon, rosewater and a blend of Gulf spices.',
 'كبسة خليجية أرز مبهر مطبوخ مع لحم الخروف والليمون الجاف وماء الورد وبهارات الخليج.'),
 
('Koshari Large',                   'كشري كبير',                 75, 1,
 'Egypt\'s national dish: lentils, macaroni, rice, topped with crispy fried onions, tangy tomato sauce and garlic vinegar.',
 'الأكلة الوطنية المصرية: عدس ومكرونة وأرز مع بصل مقرمش وصلصة طماطم حمضة وخل الثوم.'),
 
('Fattah with Meat',                'فتة باللحمة',               145, 1,
 'A festive Egyptian dish of toasted bread soaked in rich meat broth with rice, chunky tomato sauce and tender meat.',
 'فتة باللحمة لبن وخل، خبز بلدي محمر في مرق لحمة غني مع أرز وصلصة طماطم وقطع لحمة طرية.'),
 
('Fattah with Chicken',             'فتة بالفراخ',               120, 1,
 'Crispy toasted bread soaked in aromatic chicken broth with white rice, chicken and garlic tomato sauce.',
 'خبز بلدي محمر في مرق فراخ عطري مع أرز أبيض ودجاجة وصلصة طماطم بالثوم.'),
 
('Mixed Grill Platter',             'مشكل مشاوي',                250, 1,
 'A feast of kofta, kebab, shish tawook and lamb chops grilled over charcoal, served with tahini and salad.',
 'مشكل مشاوي فاخر: كفتة وكباب وشيش طاووق وكستليتة ضاني مشوية على الفحم مع طحينة وسلطة.'),
 
('Kofta',                           'كفتة',                      140, 1,
 'Seasoned minced beef and lamb skewers grilled over charcoal, served with tahini sauce and pickles.',
 'كفتة لحم بقري وضاني مبهرة مشوية على الفحم مع صلصة طحينة ومخلل.'),
 
('Kebab',                           'كباب',                      165, 1,
 'Premium lamb chunks marinated in onion, parsley and spices, grilled to perfection over charcoal.',
 'قطع خروف ممتازة متبلة بالبصل والبقدونس والبهارات، مشوية بإتقان على الفحم.'),
 
('Shish Tawook',                    'شيش طاووق',                 130, 1,
 'Marinated chicken breast cubes in yogurt, garlic and lemon, grilled on skewers until golden.',
 'قطع صدر فراخ متبلة في لبن وثوم وليمون، مشوية على أسياخ حتى تتحمر.'),
 
('Stuffed Pigeon (Hamam Mahshi)',    'حمام محشي',                 195, 1,
 'Whole Egyptian pigeon stuffed with spiced freekeh or rice and slow-roasted until golden.',
 'حمامة مصرية كاملة محشية فريكة أو أرز مبهر ومحمرة ببطء على نار هادية حتى تتحمر من الخارج.'),
 
('Roasted Duck (Batta Meshwiya)',    'بطة مشوية',                 235, 1,
 'Whole duck marinated in Egyptian spices and slow-roasted, served with freekeh rice and mango sauce.',
 'بطة كاملة متبلة بالبهارات المصرية ومشوية ببطء، تقدم مع أرز فريكة وصلصة منجا.'),
 
-- APPETIZERS (category 2)
('Baba Ghanoush',                   'بابا غنوج',                  55, 2,
 'Smoky fire-roasted eggplant blended with tahini, garlic, lemon and pomegranate seeds.',
 'باذنجان محروق مشوي مخلوط بطحينة وثوم وليمون وحبات رمان — طعم دخاني لا يُنسى.'),
 
('Fried Eggplant with Tahini',      'باذنجان مقلي بالطحينة',      55, 2,
 'Golden fried eggplant slices drizzled with creamy tahini sauce and fresh tomatoes.',
 'شرائح باذنجان مقلية ذهبية مع صلصة طحينة كريمية وطماطم طازجة.'),
 
('Alexandrian Sausage (Soujok)',     'سجق إسكندراني',              80, 2,
 'Spicy Alexandrian-style beef sausage pan-fried with peppers, onions and tomatoes.',
 'سجق إسكندراني حار مقلي مع الفلفل والبصل والطماطم — وجبة فطار شهيرة.'),
 
('Liver Alexandrian Style',         'كبدة إسكندراني',              85, 2,
 'Flash-fried beef liver tossed with hot green peppers, garlic and Alexandrian-style spices.',
 'كبدة بتلو مقلية سريعة مع الفلفل الأخضر الحار والثوم وبهارات إسكندراني.'),
 
('Tahini Salad',                    'سلطة طحينة',                  40, 2,
 'Creamy sesame tahini blended with lemon, garlic and parsley, served with warm Egyptian bread.',
 'طحينة سمسم كريمية بالليمون والثوم والبقدونس مع خبز بلدي دافئ.'),
 
('Yogurt Cucumber Salad',           'سلطة لبن بالخيار',            45, 2,
 'Chilled Egyptian yogurt with grated cucumber, fresh mint, garlic and a drizzle of olive oil.',
 'لبن مصري بارد مع خيار مبشور ونعناع طازج وثوم وزيت زيتون.'),
 
('Pickles Mix (Torshi)',             'طبق طرشي مشكل',               35, 2,
 'A colourful assortment of Egyptian pickled vegetables: turnip, cucumber, chilli and olives.',
 'طبق ملون من المخلل المصري: لفت وخيار وفلفل حار وزيتون.'),
 
('Stuffed Vine Leaves (Warak Enab)', 'ورق عنب بالزيت',             70, 2,
 'Handrolled vine leaves stuffed with herbed rice and served cold with lemon wedges.',
 'ورق عنب محشي أرز بالأعشاب يقدم بارداً مع شرائح الليمون.'),
 
-- DESSERTS (category 3)
('Om Ali',                          'أم علي',                      85, 3,
 'Egypt\'s iconic warm dessert: layers of flaky pastry baked with cream, nuts and raisins in sweet milk.',
 'حلوى مصر الأشهر: طبقات عجين فطير مخبوز بالقشطة والمكسرات والزبيب في لبن حليب حلو.'),
 
('Konafa with Cream',               'كنافة بالقشطة',               90, 3,
 'Shredded wheat pastry filled with thick Egyptian cream, soaked in sugar syrup and topped with pistachios.',
 'كنافة شعر محشية قشطة بلدي كثيفة مقلوبة في قطر سكر وفوقها فستق حلبي.'),
 
('Konafa with Cheese',              'كنافة بالجبن',                85, 3,
 'Classic konafa filled with warm melted white cheese, drenched in rose-water scented sugar syrup.',
 'كنافة كلاسيكية بجبن أبيض دافئ يذوب في الفم مغطاة في قطر بماء الورد.'),
 
('Basbousa with Cream',             'بسبوسة بالقشطة',              65, 3,
 'Semolina cake soaked in rose-water syrup, cut into diamonds and topped with thick Egyptian cream.',
 'بسبوسة سميد منقوعة في شيرة ماء الورد، مقطعة معينات ومزينة بالقشطة البلدي الكثيفة.'),
 
('Mahalabiya',                      'مهلبية',                      60, 3,
 'Silky Egyptian milk pudding scented with rose-water, garnished with crushed pistachios and coconut.',
 'مهلبية حليب ناعمة بعطر ماء الورد، مزينة بالفستق المجروش والجوز الهند.'),
 
('Rice Pudding (Roz Bel Laban)',    'رز باللبن',                   55, 3,
 'Creamy slow-cooked rice pudding with vanilla, cinnamon and a drizzle of rose-water.',
 'رز باللبن مطبوخ ببطء بالفانيلا والقرفة ورشة ماء الورد، سخن أو بارد.'),
 
('Luqmet El-Qadi',                  'لقمة القاضي',                 55, 3,
 'Light deep-fried dough balls soaked in honey and sprinkled with sesame seeds — Egyptian street classic.',
 'كرات عجينة مقلية خفيفة منقوعة في عسل نحل ورشة سمسم — كلاسيكية شوارع مصر.'),
 
-- DRINKS (category 4)
('Hibiscus (Karkade) Hot',          'كركديه ساخن',                 25, 4,
 'Deep crimson hot hibiscus tea sweetened with cane sugar — Egypt\'s most beloved hot drink.',
 'شاي كركديه أحمر ساخن محلى بقصب السكر — أشهر مشروب ساخن في مصر.'),
 
('Hibiscus (Karkade) Iced',         'كركديه بارد',                 30, 4,
 'Chilled hibiscus drink with a squeeze of lemon and mint leaves — refreshing and tangy.',
 'كركديه مثلج بعصرة ليمون وأوراق نعناع — منعش وحمضي.'),
 
('Tamarind (Tamr Hindi)',           'تمر هندي',                    30, 4,
 'Sweet and tangy tamarind drink steeped overnight, served cold with a hint of rose-water.',
 'مشروب التمر الهندي المنقوع طوال الليل، يقدم بارداً برشة ماء الورد.'),
 
('Sahlab',                          'سحلب',                        45, 4,
 'Warm creamy orchid-root drink topped with cinnamon, coconut and crushed nuts — Egyptian winter staple.',
 'سحلب ساخن كريمي مرشوش بالقرفة والجوز الهند والمكسرات — مشروب شتاء مصري أصيل.'),
 
('Mint Tea',                        'شاي بالنعناع',                25, 4,
 'Fresh-brewed black tea with generous sprigs of fresh mint and natural cane sugar.',
 'شاي أسود مخمر مع أغصان نعناع طازج وسكر قصب طبيعي.'),
 
('Fresh Mango Juice',               'عصير مانجو طازج',             50, 4,
 'Pure blended Egyptian Alphonso mango juice, served chilled with no added sugar.',
 'عصير مانجا الفونسو مصري طازج خالص بدون سكر مضاف، بارد وكثيف.'),
 
('Fresh Guava Juice',               'عصير جوافة طازج',             50, 4,
 'Thick Egyptian pink guava blended fresh, served cold with a pinch of salt.',
 'جوافة مصرية وردية سميكة معصورة طازج، بارد مع رشة ملح.'),
 
('Lemon with Mint (Limonada)',      'ليمون بالنعناع',              35, 4,
 'Egyptian-style freshly squeezed lemon juice blended with fresh mint, ice and a touch of sugar.',
 'ليمون مصري طازج معصور مع نعناع طازج وثلج وقليل سكر — منعش في الصيف.'),
 
('Mineral Water',                   'مياه معدنية',                 20, 4,
 'Chilled still mineral water.',
 'مياه معدنية باردة.');
 
-- ── SHIFTS ───────────────────────────────────────────────────
INSERT IGNORE INTO Shifts (start_time, end_time, day_of_week) VALUES
('08:00','16:00','Monday'),   ('16:00','00:00','Monday'),
('08:00','16:00','Tuesday'),  ('16:00','00:00','Tuesday'),
('08:00','16:00','Wednesday'),('16:00','00:00','Wednesday'),
('08:00','16:00','Thursday'), ('16:00','00:00','Thursday'),
('08:00','16:00','Friday'),   ('16:00','00:00','Friday'),
('10:00','18:00','Saturday'), ('18:00','02:00','Saturday'),
('10:00','18:00','Sunday'),   ('18:00','02:00','Sunday');
 
-- ── SHIFTS HAS EMPLOYEE ──────────────────────────────────────
INSERT IGNORE INTO Shifts_has_Employee (Shifts_Shift_id, Employee_Employee_id) VALUES
(1,1),(1,3),(1,5),(2,2),(2,4),(2,6),
(3,1),(3,3),(4,8),(4,9),(5,2),(5,10),
(6,1),(6,4),(7,3),(7,5),(8,2),(8,6),
(9,8),(9,9),(10,1),(10,10),(11,2),(11,5),
(12,3),(12,6),(13,4),(13,7),(14,8),(14,9);
 
-- ── RESERVATIONS ─────────────────────────────────────────────
INSERT IGNORE INTO Reservation (reservation_time, number_of_people, status, Customer_Customer_id, Restaurant_Table_id, Special_request, reservation_type) VALUES
('2026-05-06 13:00:00', 2,'Confirmed', 1, 1, 'Window seat please',        'Online'),
('2026-05-06 14:00:00', 4,'Confirmed', 2, 3, 'Birthday celebration',      'Online'),
('2026-05-06 19:00:00', 6,'Confirmed', 3, 6, 'Vegetarian options needed', 'Phone'),
('2026-05-06 20:00:00', 2,'Confirmed', 4, 2, NULL,                        'Walk-in'),
('2026-05-07 13:30:00', 8,'Confirmed', 5, 8, 'Anniversary dinner',        'Online'),
('2026-05-07 19:00:00', 4,'Confirmed', 6, 5, 'Nut allergy',               'Phone'),
('2026-05-07 20:30:00',10,'Confirmed', 7,10, 'Business dinner',           'Online'),
('2026-05-08 12:00:00', 2,'Confirmed', 8,11, NULL,                        'Walk-in'),
('2026-05-08 18:00:00', 6,'Confirmed', 9, 7, 'Kids menu needed',          'Online'),
('2026-05-09 19:30:00', 4,'Confirmed',10, 4, 'High chair needed',         'Phone');
 
-- ── ORDERS ───────────────────────────────────────────────────
INSERT IGNORE INTO `Order` ( total_price, order_type, order_status, Employee_Employee_id, Customer_Customer_id, Restaurant_Table_id) VALUES
( 370.00,'Dine-in',  'Delivered', 1, 1, 1),
( 520.00,'Dine-in',  'Delivered', 2, 2, 3),
( 680.00,'Dine-in',  'Preparing', 1, 3, 6),
( 310.00,'Dine-in',  'Ready',     2, 4, 2),
( 980.00,'Dine-in',  'Delivered', 8, 5, 8),
( 420.00,'Delivery', 'Delivered', 1, 6,NULL),
( 230.00,'Takeaway', 'Delivered', 5, 7,NULL),
( 890.00,'Dine-in',  'Delivered', 2, 8,10),
( 475.00,'Dine-in',  'Delivered', 1, 9, 7),
( 245.00,'Takeaway', 'Delivered', 5,10,NULL);
 
-- ── ORDER HAS MENU ITEMS ─────────────────────────────────────
INSERT IGNORE INTO Order_has_Menu_item (Order_id, Menu_item_id, quantity) VALUES
(1, 1,1),(1,13,1),(1,16,1),(1,30,2),
(2, 8,1),(2,10,1),(2,17,1),(2,19,2),
(3, 6,2),(3, 9,1),(3,20,1),(3,21,1),
(4,15,2),(4,18,2),(4,22,1),
(5, 9,2),(5,10,1),(5,16,2),(5,19,3),
(6, 1,1),(6, 3,2),(6,18,2),(6,21,1),
(7,15,1),(7,13,1),(7, 7,2),
(8, 8,2),(8,10,1),(8, 6,1),(8,16,2),(8,19,3),
(9, 9,1),(9,12,1),(9,17,2),(9,20,1),
(10,2,1),(10,13,1),(10,18,2);
 
-- ── INVOICES ─────────────────────────────────────────────────
UPDATE Inovices SET payment_status='Paid', payment_method='Card' WHERE Order_Order_id IN (1,2,5,8,9,10);
UPDATE Inovices SET payment_status='Paid', payment_method='Cash' WHERE Order_Order_id IN (6,7);
UPDATE Inovices SET payment_status='Unpaid'                       WHERE Order_Order_id IN (3,4);
 
-- ── REVIEWS ──────────────────────────────────────────────────
INSERT IGNORE INTO Review (food_rating, comment, Customer_Customer_id, Order_Order_id, service_rating, driver_rating, Employee_Employee_id) VALUES
(5,'Amazing! The Mandi rice is the best in Cairo.',    1,1,5,NULL,1),
(4,'Warak Enab bil Kawarea was unbelievable.',          2,2,4,NULL,2),
(5,'Om Ali here is exactly like grandma used to make.',5,5,5,NULL,8),
(4,'Fast delivery, food still hot!',                   6,6,4,5,  1),
(3,'Good food, service a bit slow.',                   9,9,3,NULL,1),
(5,'Tagine Okawi is a masterpiece!',                   8,8,5,NULL,2);
 
-- ── DELIVERY DETAILS ─────────────────────────────────────────
INSERT IGNORE INTO Delivery_Details (Address, Delivery_status, Driver_id, Order_id, Employee_Employee_id, estimated_arrival_time) VALUES
('12 Zamalek, Cairo',   'Delivered',        2, 6, 1,'45 min'),
('8 Heliopolis, Cairo', 'Out for Delivery',  1, 3, 2,'30 min');
 
-- ── EXPENSES ─────────────────────────────────────────────────
INSERT IGNORE INTO Expenses (description, amount, expense_date, category, Managers_manager_id) VALUES
('Monthly electricity bill',     3500.00,'2026-05-01','Utilities',   1),
('Meat & lamb weekly purchase',  9500.00,'2026-05-02','Ingredients', 3),
('Refrigerator maintenance',     1200.00,'2026-05-03','Maintenance', 1),
('Social media ads - May',       2000.00,'2026-05-01','Marketing',   1),
('Vegetables & spices purchase', 2200.00,'2026-05-04','Ingredients', 3),
('Staff salaries - April',      45000.00,'2026-05-05','Salaries',    1),
('Water bill',                    600.00,'2026-05-01','Utilities',   1),
('Cooking equipment',            5500.00,'2026-05-03','Maintenance', 3);
 
-- ── PAYROLL ──────────────────────────────────────────────────
INSERT IGNORE INTO Payroll (basic_salary, bonuses, deductions, payment_date, Employee_Employee_id) VALUES
('3500','500','0',  '2026-04-30',1),('3500','300','0',  '2026-04-30',2),
('6000','800','0',  '2026-04-30',3),('5500','700','0',  '2026-04-30',4),
('4000','400','0',  '2026-04-30',5),('3800','300','0',  '2026-04-30',6),
('2500','200','0',  '2026-04-30',7),('3500','500','100','2026-04-30',8),
('4500','600','0',  '2026-04-30',9),('5800','700','0',  '2026-04-30',10);
 
-- ── OFFERS ───────────────────────────────────────────────────
INSERT IGNORE INTO Offers (title, discount_percentage, start_date, end_date, Menu_item_item_id) VALUES
('Ramadan Special — Mandi',  20.00,'2026-05-01','2026-05-31', 9),
('Happy Hour Drinks',        15.00,'2026-05-01','2026-05-31',40),
('Weekend Sweets — Om Ali',  10.00,'2026-05-01','2026-05-31',29),
('Lunch Deal — Koshari',     15.00,'2026-05-01','2026-05-15',13);
 
-- ── MENU ITEM HAS INGREDIENTS ────────────────────────────────
INSERT IGNORE INTO Menu_item_has_Ingredients (Menu_item_item_id, Ingredients_Ingredients_id) VALUES
(1, 3),(1, 6),(1, 7),
(2,10),(2, 7),(2, 1),
(3,14),(3, 2),(3, 5),
(6,10),(6, 1),(6, 7),
(7,10),(7, 3),(7, 6),
(8,11),(8, 3),(8, 4),
(9, 4),(9, 3),(9, 8),
(13,4),(13,7),(13,5),
(16,2),(16,6),(16,4),
(17,2),(17,6),(17,7),
(29,15),(29,16),(29,17),
(30,16),(30,18),(30,19);
 
SET SQL_SAFE_UPDATES = 1;
