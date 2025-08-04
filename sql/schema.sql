CREATE DATABASE IF NOT EXISTS books_archive CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE books_archive;

CREATE TABLE IF NOT EXISTS books (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    source ENUM('libgenli','libgenrs','zlib') NOT NULL,
    source_id VARCHAR(64) NOT NULL,
    title TEXT NOT NULL,
    author TEXT,
    language VARCHAR(32),
    extension VARCHAR(16) NOT NULL,
    filesize_bytes INT UNSIGNED NOT NULL,
    filesize_mb DECIMAL(10,4) AS (filesize_bytes / 1048576) STORED,
    md5 CHAR(32) NOT NULL,
    identifier VARCHAR(255),
    isbn10 CHAR(10),
    isbn13 CHAR(13),
    year VARCHAR(16),
    publisher VARCHAR(255),
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uniq_source (source, source_id),
    UNIQUE KEY uniq_md5_source (source, md5),
    KEY idx_md5 (md5),
    KEY idx_title (title(255)),
    KEY idx_author (author(255)),
    KEY idx_isbn10 (isbn10),
    KEY idx_isbn13 (isbn13),
    KEY idx_extension (extension)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
