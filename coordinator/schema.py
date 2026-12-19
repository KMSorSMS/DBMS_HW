"""Relational table DDL definitions and column metadata."""

from __future__ import annotations

from typing import Dict, List

TABLE_COLUMNS: Dict[str, List[str]] = {
    "user": [
        "timestamp", "id", "uid", "name", "gender", "email", "phone",
        "dept", "grade", "language", "region", "role", "preferTags", "obtainedCredits",
    ],
    "article": [
        "timestamp", "id", "aid", "title", "category", "abstract",
        "articleTags", "authors", "language", "text", "image", "video",
    ],
    "user_read": [
        "timestamp", "id", "uid", "aid", "readTimeLength",
        "agreeOrNot", "commentOrNot", "shareOrNot", "commentDetail",
    ],
    "be_read": [
        "id", "timestamp", "aid", "readNum", "readUidList",
        "commentNum", "commentUidList", "agreeNum", "agreeUidList",
        "shareNum", "shareUidList",
    ],
    "popular_rank": [
        "id", "timestamp", "temporalGranularity", "articleAidList",
    ],
}

PRIMARY_KEYS: Dict[str, str] = {
    "user": "uid",
    "article": "aid",
    "user_read": "id",
    "be_read": "aid",
    "popular_rank": "id",
}

DDL_STATEMENTS: Dict[str, str] = {
    "user": """
        CREATE TABLE IF NOT EXISTS `user` (
            `timestamp` BIGINT NOT NULL,
            `id` VARCHAR(16) NOT NULL,
            `uid` VARCHAR(16) NOT NULL,
            `name` VARCHAR(64) DEFAULT NULL,
            `gender` VARCHAR(16) DEFAULT NULL,
            `email` VARCHAR(64) DEFAULT NULL,
            `phone` VARCHAR(32) DEFAULT NULL,
            `dept` VARCHAR(32) DEFAULT NULL,
            `grade` VARCHAR(16) DEFAULT NULL,
            `language` VARCHAR(8) DEFAULT NULL,
            `region` VARCHAR(32) NOT NULL,
            `role` VARCHAR(16) DEFAULT NULL,
            `preferTags` VARCHAR(64) DEFAULT NULL,
            `obtainedCredits` INT DEFAULT 0,
            PRIMARY KEY (`uid`),
            UNIQUE KEY `uk_user_id` (`id`),
            KEY `idx_user_region` (`region`),
            KEY `idx_user_dept` (`dept`),
            KEY `idx_user_lang` (`language`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "article": """
        CREATE TABLE IF NOT EXISTS `article` (
            `timestamp` BIGINT NOT NULL,
            `id` VARCHAR(16) NOT NULL,
            `aid` VARCHAR(16) NOT NULL,
            `title` VARCHAR(128) DEFAULT NULL,
            `category` VARCHAR(32) NOT NULL,
            `abstract` VARCHAR(255) DEFAULT NULL,
            `articleTags` VARCHAR(64) DEFAULT NULL,
            `authors` VARCHAR(64) DEFAULT NULL,
            `language` VARCHAR(8) DEFAULT NULL,
            `text` VARCHAR(128) DEFAULT NULL,
            `image` VARCHAR(255) DEFAULT NULL,
            `video` VARCHAR(128) DEFAULT NULL,
            PRIMARY KEY (`aid`),
            UNIQUE KEY `uk_article_id` (`id`),
            KEY `idx_article_category` (`category`),
            KEY `idx_article_lang` (`language`),
            KEY `idx_article_tags` (`articleTags`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "user_read": """
        CREATE TABLE IF NOT EXISTS `user_read` (
            `timestamp` BIGINT NOT NULL,
            `id` VARCHAR(16) NOT NULL,
            `uid` VARCHAR(16) NOT NULL,
            `aid` VARCHAR(16) NOT NULL,
            `readTimeLength` INT DEFAULT 0,
            `agreeOrNot` TINYINT DEFAULT 0,
            `commentOrNot` TINYINT DEFAULT 0,
            `shareOrNot` TINYINT DEFAULT 0,
            `commentDetail` VARCHAR(255) DEFAULT NULL,
            PRIMARY KEY (`id`),
            KEY `idx_read_uid` (`uid`),
            KEY `idx_read_aid` (`aid`),
            KEY `idx_read_ts` (`timestamp`),
            KEY `idx_read_agree` (`agreeOrNot`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "be_read": """
        CREATE TABLE IF NOT EXISTS `be_read` (
            `id` VARCHAR(16) NOT NULL,
            `timestamp` BIGINT NOT NULL,
            `aid` VARCHAR(16) NOT NULL,
            `readNum` INT DEFAULT 0,
            `readUidList` MEDIUMTEXT,
            `commentNum` INT DEFAULT 0,
            `commentUidList` MEDIUMTEXT,
            `agreeNum` INT DEFAULT 0,
            `agreeUidList` MEDIUMTEXT,
            `shareNum` INT DEFAULT 0,
            `shareUidList` MEDIUMTEXT,
            PRIMARY KEY (`aid`),
            UNIQUE KEY `uk_beread_id` (`id`),
            KEY `idx_beread_readnum` (`readNum`),
            KEY `idx_beread_agreenum` (`agreeNum`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
    "popular_rank": """
        CREATE TABLE IF NOT EXISTS `popular_rank` (
            `id` VARCHAR(32) NOT NULL,
            `timestamp` BIGINT NOT NULL,
            `temporalGranularity` VARCHAR(16) NOT NULL,
            `articleAidList` VARCHAR(255) NOT NULL,
            PRIMARY KEY (`id`),
            KEY `idx_pop_granularity` (`temporalGranularity`),
            KEY `idx_pop_ts` (`timestamp`)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """,
}

ALL_TABLES = ["user", "article", "user_read", "be_read", "popular_rank"]
