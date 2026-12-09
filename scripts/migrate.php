<?php
/**
 * AtomicFlix Database Migration Script
 * Migrates library.json to MySQL and sets up other required tables.
 */

require_once __DIR__ . '/../api/v1/db.php';

// Check for arguments
$isDev = false;
$isProd = false;

if (isset($argv)) {
    if (in_array('dev', $argv)) {
        $isDev = true;
    }
    if (in_array('prod', $argv)) {
        $isProd = true;
    }
}

// Enforce explicit choice
if (!$isDev && !$isProd) {
    die("Usage: php scripts/migrate.php [dev|prod]\nError: No environment specified. Please use 'dev' for development or 'prod' for production.\n");
}

if ($isDev && $isProd) {
    die("Error: Please specify either 'dev' or 'prod', not both.\n");
}

// Check if we can get a DB connection
try {
    $pdo = getDbConnection($isDev);
} catch (Exception $e) {
    die("Database Connection Error: " . $e->getMessage() . "\n");
}

if ($isDev) {
    echo "Starting migration (DEV)...\n";
} else {
    echo "Starting migration (PROD)...\n";
}

// --- Tables ---
echo "Ensuring required tables exist...\n";

// Users table (Required for Creator Portal)
$pdo->exec("CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE,
    role ENUM('admin', 'user') DEFAULT 'user',
    profile_bio TEXT,
    avatar_url VARCHAR(255),
    facebook_id VARCHAR(255),
    twitter_id VARCHAR(255),
    google_id VARCHAR(255),
    is_banned BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) COLLATE utf8mb4_unicode_ci;");

// --- Creator Portal Tables ---
$pdo->exec("CREATE TABLE IF NOT EXISTS creator_submissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    submission_type ENUM('video', 'profile', 'pitch', 'podcast_irl', 'asset_upload', 'message'),
    title VARCHAR(255),
    creator_name VARCHAR(255),
    contact_email VARCHAR(255),
    project_type VARCHAR(100),
    genre VARCHAR(100),
    runtime VARCHAR(50),
    description TEXT,
    external_video_url VARCHAR(255),
    trailer_url VARCHAR(255),
    website_url VARCHAR(255),
    social_links TEXT,
    status ENUM('pending', 'reviewing', 'accepted', 'rejected', 'archived') DEFAULT 'pending',
    rights_confirmed BOOLEAN DEFAULT FALSE,
    metadata_json TEXT,
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) COLLATE utf8mb4_unicode_ci;");

$pdo->exec("CREATE TABLE IF NOT EXISTS creator_submission_files (
    id INT AUTO_INCREMENT PRIMARY KEY,
    submission_id INT,
    user_id INT,
    file_category VARCHAR(50),
    original_filename VARCHAR(255),
    stored_filename VARCHAR(255),
    storage_path VARCHAR(255),
    public_url VARCHAR(255),
    mime_type VARCHAR(100),
    extension VARCHAR(10),
    size_bytes BIGINT,
    checksum VARCHAR(64),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (submission_id) REFERENCES creator_submissions(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) COLLATE utf8mb4_unicode_ci;");

$pdo->exec("CREATE TABLE IF NOT EXISTS creator_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT,
    subject VARCHAR(255),
    message TEXT,
    status ENUM('unread', 'read', 'replied', 'archived') DEFAULT 'unread',
    admin_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) COLLATE utf8mb4_unicode_ci;");

// --- Default Users ---

// --- Create Admin, Demo, and Guest Users ---
echo "Creating default users if they do not exist...\n";

$adminUsername = $_ENV['ADMIN_USER'] ?? 'admin';
$adminPassword = $_ENV['ADMIN_PASS'] ?? 'mermaid';
$demoUsername = $_ENV['DEMO_USER'] ?? 'user';
$demoPassword = $_ENV['DEMO_PASS'] ?? 'password';

$stmtCheck = $pdo->prepare("SELECT id FROM users WHERE username = ?");
$stmtUser = $pdo->prepare("INSERT INTO users (username, password, email, role, profile_bio, avatar_url, facebook_id, twitter_id, google_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)");

// Admin user
$stmtCheck->execute([$adminUsername]);
if (!$stmtCheck->fetch()) {
    $stmtUser->execute([
        $adminUsername,
        password_hash($adminPassword, PASSWORD_DEFAULT),
        'admin@atomicflix.com',
        'admin',
        'AtomicFlix System Administrator. Retro sci-fi enthusiast and data archivist.',
        'assets/images/avatars/admin.jpg',
        'fb_admin_123',
        'tw_admin_123',
        'gg_admin_123'
    ]);
} else {
    echo "Admin user '$adminUsername' already exists, skipping.\n";
}

// Demo user
$stmtCheck->execute([$demoUsername]);
if (!$stmtCheck->fetch()) {
    $stmtUser->execute([
        $demoUsername,
        password_hash($demoPassword, PASSWORD_DEFAULT),
        'user@atomicflix.com',
        'user',
        'A casual traveler through time and space. I love classic pulp adventures and cosmic horror.',
        'assets/images/avatars/user.jpg',
        null,
        null,
        null
    ]);
} else {
    echo "Demo user '$demoUsername' already exists, skipping.\n";
}

// Guest user (generic)
$stmtCheck->execute(['guest']);
if (!$stmtCheck->fetch()) {
    $stmtUser->execute([
        'guest',
        password_hash(bin2hex(random_bytes(16)), PASSWORD_DEFAULT),
        'guest@atomicflix.com',
        'user',
        'Guest explorer of AtomicFlix.',
        'assets/images/avatars/guest.jpg',
        null,
        null,
        null
    ]);
} else {
    echo "Guest user already exists, skipping.\n";
}

echo "Migration completed successfully!\n";
?>
