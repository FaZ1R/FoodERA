USE `db-diet-tj`;

-- 管理员：admin / admin123
INSERT INTO `user` (username, password, nickname, role) VALUES
('admin', 'pbkdf2_sha256$260000$seed$0EXAMPLEHASH=', '系统管理员', 1);
-- 学生：stu001-stu003 密码统一 stu123
INSERT INTO `user` (username, password, nickname, role, gender, height_cm, weight_kg, allergy, taste_prefer, health_goal) VALUES
('stu001', 'pbkdf2_sha256$260000$seed$0EXAMPLEHASH=', '小王', 0, 1, 175, 68.5, '花生', '辣,咸鲜', '增肌'),
('stu002', 'pbkdf2_sha256$260000$seed$0EXAMPLEHASH=', '小李', 0, 2, 162, 50.0, '海鲜', '清淡,甜', '减脂'),
('stu003', 'pbkdf2_sha256$260000$seed$0EXAMPLEHASH=', '小张', 0, 1, 180, 78.0, '',   '辣',      '普通');

-- 校内食堂
INSERT INTO `merchant` (name, location, open_time) VALUES
('一食堂一楼', '教学区北门', '10:30-13:30'),
('一食堂二楼', '教学区北门', '10:30-13:30'),
('二食堂',     '宿舍区西门', '10:30-13:30');

-- 菜品（部分示例，可继续扩充到 30+ 保证 RAG 检索多样）
INSERT INTO `dish` (merchant_id, name, category, taste, ingredients, calorie, protein_g, fat_g, carb_g, price, spicy_level, is_vegetarian, description) VALUES
(1, '宫保鸡丁盖饭', '主食', '辣,咸鲜', '鸡肉,花生,黄瓜,米饭', 780, 32.0, 22.0, 95.0, 15.00, 2, 0, '经典川菜盖饭，含花生。'),
(1, '番茄鸡蛋面',   '主食', '清淡',    '面条,鸡蛋,番茄',      620, 22.0, 12.0, 90.0, 12.00, 0, 1, '家常番茄鸡蛋面，热量适中。'),
(1, '红烧牛肉饭',   '主食', '咸鲜',    '牛肉,土豆,米饭',      850, 40.0, 25.0, 92.0, 18.00, 1, 0, '牛肉高蛋白，适合增肌。'),
(2, '麻辣香锅',     '荤菜', '辣',      '藕片,肉片,青菜,豆皮',  920, 30.0, 40.0, 60.0, 22.00, 3, 0, '重口味，热量高。'),
(2, '清蒸鱼套餐',   '荤菜', '清淡',    '鲈鱼,青菜,米饭',       520, 30.0, 8.0,  70.0, 20.00, 0, 0, '低脂高蛋白，适合减脂。'),
(2, '素炒时蔬饭',   '素菜', '清淡',    '西兰花,胡萝卜,米饭',   480, 12.0, 6.0,  85.0, 10.00, 0, 1, '纯素，热量低。'),
(3, '兰州拉面',     '主食', '咸鲜',    '面条,牛肉,萝卜',       700, 25.0, 15.0, 100.0, 13.00, 1, 0, '汤面，饱腹感强。'),
(3, '酸辣粉',       '主食', '辣,酸',   '红薯粉,花生,榨菜',     560, 10.0, 18.0, 82.0, 10.00, 2, 1, '含花生，热量适中。'),
(3, '皮蛋瘦肉粥',   '主食', '清淡',    '大米,皮蛋,瘦肉',       380, 15.0, 8.0,  55.0, 8.00,  0, 0, '易消化，适合肠胃不适。');

-- 一些用餐历史，供 RAG 检索
INSERT INTO `meal_history` (user_id, dish_id, eaten_at, rating, feedback) VALUES
(2, 2, NOW() - INTERVAL 1 DAY, 5, '很清淡，喜欢'),
(2, 5, NOW() - INTERVAL 2 DAY, 4, '鱼很嫩'),
(2, 6, NOW() - INTERVAL 3 DAY, 4, '素菜不错'),
(3, 1, NOW() - INTERVAL 1 DAY, 5, '够辣'),
(3, 4, NOW() - INTERVAL 2 DAY, 5, '香锅香');