
-- =====================================================
-- 学生午餐推荐系统 数据库结构
-- 学校：泰京北方大学
-- 字符集：utf8mb4
-- =====================================================

CREATE DATABASE IF NOT EXISTS `db-diet-tj`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

USE `db-diet-tj`;

-- ---------- 用户表 ----------
CREATE TABLE IF NOT EXISTS `user` (
  `id`            BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '主键',
  `username`      VARCHAR(64)  NOT NULL COMMENT '登录名/学号',
  `password`      VARCHAR(128) NOT NULL COMMENT '密码(PBKDF2 哈希)',
  `nickname`      VARCHAR(64)  NULL COMMENT '昵称',
  `role`          TINYINT      NOT NULL DEFAULT 0 COMMENT '角色 0=学生 1=管理员',
  `gender`        TINYINT      NULL DEFAULT 0 COMMENT '性别 0=未知 1=男 2=女',
  `height_cm`     SMALLINT     NULL COMMENT '身高 cm',
  `weight_kg`     DECIMAL(5,2) NULL COMMENT '体重 kg',
  `allergy`       VARCHAR(255) NULL COMMENT '过敏原(逗号分隔)',
  `taste_prefer`  VARCHAR(255) NULL COMMENT '口味偏好，例：辣,甜,清淡',
  `health_goal`   VARCHAR(64)  NULL COMMENT '健康目标：减脂/增肌/普通',
  `is_active`     TINYINT      NOT NULL DEFAULT 1 COMMENT '是否启用',
  `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_username` (`username`)
) ENGINE=InnoDB COMMENT='用户表';

-- ---------- 商家表 ----------
CREATE TABLE IF NOT EXISTS `merchant` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `name`       VARCHAR(128) NOT NULL COMMENT '商家名称',
  `location`   VARCHAR(255) NULL COMMENT '位置描述',
  `open_time`  VARCHAR(64)  NULL COMMENT '营业时段',
  `is_active`  TINYINT      NOT NULL DEFAULT 1,
  `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB COMMENT='商家/档口表';

-- ---------- 菜品表 ----------
CREATE TABLE IF NOT EXISTS `dish` (
  `id`           BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `merchant_id`  BIGINT UNSIGNED NOT NULL COMMENT '所属商家',
  `name`         VARCHAR(128) NOT NULL COMMENT '菜名',
  `category`     VARCHAR(64)  NULL COMMENT '类别',
  `taste`        VARCHAR(64)  NULL COMMENT '口味标签',
  `ingredients`  VARCHAR(255) NULL COMMENT '主要原料',
  `calorie`      INT          NULL COMMENT '每份热量 kcal',
  `protein_g`    DECIMAL(6,2) NULL COMMENT '蛋白质 g',
  `fat_g`        DECIMAL(6,2) NULL COMMENT '脂肪 g',
  `carb_g`       DECIMAL(6,2) NULL COMMENT '碳水 g',
  `price`        DECIMAL(6,2) NOT NULL DEFAULT 0 COMMENT '价格',
  `spicy_level`  TINYINT      NOT NULL DEFAULT 0 COMMENT '辣度 0-3',
  `is_vegetarian` TINYINT     NOT NULL DEFAULT 0 COMMENT '是否素食',
  `description`  TEXT         NULL COMMENT '简介',
  `image_url`    VARCHAR(255) NULL,
  `is_active`    TINYINT      NOT NULL DEFAULT 1,
  `created_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_merchant` (`merchant_id`),
  KEY `idx_category` (`category`)
) ENGINE=InnoDB COMMENT='菜品表';

-- ---------- 用餐历史 ----------
CREATE TABLE IF NOT EXISTS `meal_history` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `dish_id`    BIGINT UNSIGNED NOT NULL,
  `eaten_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '用餐时间',
  `rating`     TINYINT      NULL COMMENT '评分 1-5',
  `feedback`   VARCHAR(255) NULL COMMENT '用户反馈',
  `type`       VARCHAR(10)  NOT NULL DEFAULT 'eaten' COMMENT 'want=想吃意向, eaten=已实际用餐',
  PRIMARY KEY (`id`),
  KEY `idx_user_time` (`user_id`, `eaten_at`),
  KEY `idx_user_type` (`user_id`, `type`),
  KEY `idx_dish` (`dish_id`)
) ENGINE=InnoDB COMMENT='用餐历史';

-- ---------- 推荐记录 ----------
CREATE TABLE IF NOT EXISTS `recommendation` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `dish_ids`   VARCHAR(255) NOT NULL COMMENT '推荐的菜品id列表',
  `reason`     TEXT         NULL COMMENT 'LLM 推荐理由',
  `accepted`   TINYINT      NULL COMMENT '用户是否采纳 1/0',
  `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user_time` (`user_id`, `created_at`)
) ENGINE=InnoDB COMMENT='推荐日志';

-- ---------- 评价表 ----------
CREATE TABLE IF NOT EXISTS `evaluation` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL,
  `rating`     TINYINT      NULL COMMENT '星级评分 1-5',
  `feedback`   TEXT         NULL COMMENT '详细反馈/问卷答案 JSON',
  `is_survey`  TINYINT      NOT NULL DEFAULT 0 COMMENT '0=快速评分 1=完成问卷',
  `credits`    INT          NOT NULL DEFAULT 0 COMMENT '本次获得积分',
  `created_at` DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_user` (`user_id`),
  KEY `idx_user_time` (`user_id`, `created_at`)
) ENGINE=InnoDB COMMENT='用户评价';

-- ---------- 社区帖子表 ----------
CREATE TABLE IF NOT EXISTS `community_post` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '作者',
  `title`      VARCHAR(200) NOT NULL COMMENT '标题',
  `content`    TEXT         NOT NULL COMMENT '正文',
  `image`      VARCHAR(500) NULL     COMMENT '帖子配图路径',
  `created_at` DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_user` (`user_id`),
  KEY `idx_created` (`created_at`)
) ENGINE=InnoDB COMMENT='社区帖子';

-- ---------- 社区评论表 ----------
CREATE TABLE IF NOT EXISTS `community_comment` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id`    BIGINT UNSIGNED NOT NULL COMMENT '帖子',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '评论人',
  `content`    TEXT         NOT NULL COMMENT '评论内容',
  `created_at` DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_post` (`post_id`),
  KEY `idx_user` (`user_id`)
) ENGINE=InnoDB COMMENT='社区评论';

-- ---------- 社区点赞表 ----------
CREATE TABLE IF NOT EXISTS `community_post_like` (
  `id`         BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `post_id`    BIGINT UNSIGNED NOT NULL COMMENT '帖子',
  `user_id`    BIGINT UNSIGNED NOT NULL COMMENT '点赞人',
  `created_at` DATETIME(6)  NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_post` (`user_id`, `post_id`),
  KEY `idx_post` (`post_id`)
) ENGINE=InnoDB COMMENT='社区帖子点赞';
