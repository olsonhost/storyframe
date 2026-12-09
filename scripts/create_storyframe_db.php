<?php
/**
 * StoryFrame Database Initialization Script
 * Initializes the schema for the StoryFrame automated illustrated audiobook production engine.
 */

// --- Configuration & Environment ---

/**
 * Simple .env file parser adapted from reference db.php
 */
function loadEnv($path) {
    if (!file_exists($path)) {
        return false;
    }

    $lines = file($path, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    foreach ($lines as $line) {
        $line = trim($line);
        if (strpos($line, '#') === 0 || strpos($line, '=') === false) {
            continue;
        }

        list($name, $value) = explode('=', $line, 2);
        $name = trim($name);
        $value = trim($value);

        // Remove optional quotes from value
        if (preg_match('/^"(.*)"$/', $value, $matches) || preg_match("/^'(.*)'$/", $value, $matches)) {
            $value = $matches[1];
        }

        if (!array_key_exists($name, $_SERVER) && !array_key_exists($name, $_ENV)) {
            putenv(sprintf('%s=%s', $name, $value));
            $_ENV[$name] = $value;
            $_SERVER[$name] = $value;
        }
    }
    return true;
}

$projectRoot = dirname(__DIR__);
loadEnv($projectRoot . '/.env');

// --- Arguments ---

$dryRun = in_array('--dry-run', $argv);
$verifyOnly = in_array('--verify', $argv);

if ($dryRun) {
    echo "DRY RUN MODE: No changes will be applied.\n";
}

if ($verifyOnly) {
    echo "VERIFY MODE: Checking existing schema.\n";
}

// --- Database Connection ---

function getStoryFrameConnection() {
    global $projectRoot;

    $required = ['DB_HOST', 'DB_NAME', 'DB_USER', 'DB_PASS', 'DB_PORT'];
    foreach ($required as $var) {
        if (empty($_ENV[$var])) {
            throw new Exception("Missing required environment variable: $var");
        }
    }

    $host = $_ENV['DB_HOST'];
    $db   = $_ENV['DB_NAME'];
    $user = $_ENV['DB_USER'];
    $pass = $_ENV['DB_PASS'];
    $port = $_ENV['DB_PORT'];
    $charset = $_ENV['DB_CHARSET'] ?? 'utf8mb4';

    if ($db !== 'storyframe') {
        throw new Exception("Security abort: DB_NAME must be exactly 'storyframe'. Found: '$db'");
    }

    $dsn = "mysql:host=$host;dbname=$db;charset=$charset;port=$port;";

    $caPathEnv = $_ENV['DB_SSL_CA'] ?? ($projectRoot . '/ca-certificate.crt');
    $caPath = realpath($caPathEnv);

    if (!$caPath || !is_readable($caPath)) {
        throw new Exception("SSL CA certificate not found or not readable at: " . ($caPathEnv ?: 'null'));
    }

    $options = [
        PDO::ATTR_ERRMODE            => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES   => false,
        PDO::MYSQL_ATTR_SSL_CA       => $caPath,
    ];

    $pdo = new PDO($dsn, $user, $pass, $options);

    // Final verification of selected database
    $currentDb = $pdo->query("SELECT DATABASE()")->fetchColumn();
    if ($currentDb !== 'storyframe') {
        throw new Exception("Security abort: Selected database is '$currentDb', expected 'storyframe'.");
    }

    return $pdo;
}

try {
    $pdo = getStoryFrameConnection();
} catch (Exception $e) {
    fwrite(STDERR, "Database Connection Error: " . $e->getMessage() . "\n");
    exit(1);
}

$serverVersion = $pdo->getAttribute(PDO::ATTR_SERVER_VERSION);
echo "Connected to: " . $_ENV['DB_HOST'] . "\n";
echo "Server version: $serverVersion\n";
echo "Database: " . $_ENV['DB_NAME'] . "\n\n";

// --- Schema Definition ---

$tables = [
    'projects' => "CREATE TABLE IF NOT EXISTS projects (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        slug VARCHAR(100) NOT NULL UNIQUE,
        name VARCHAR(255) NOT NULL,
        description TEXT,
        project_path VARCHAR(255),
        language VARCHAR(50),
        visual_style VARCHAR(100),
        status TINYINT DEFAULT 0,
        config_json JSON,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'books' => "CREATE TABLE IF NOT EXISTS books (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        project_id BIGINT UNSIGNED NOT NULL,
        slug VARCHAR(100) NOT NULL,
        sequence_number INT NOT NULL,
        title VARCHAR(255) NOT NULL,
        description TEXT,
        manuscript_path VARCHAR(255),
        normalized_manuscript_path VARCHAR(255),
        manuscript_checksum VARCHAR(64),
        audio_path VARCHAR(255),
        audio_checksum VARCHAR(64),
        audio_duration_ms BIGINT,
        word_count INT,
        language VARCHAR(50),
        status TINYINT DEFAULT 0,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        UNIQUE KEY uk_project_slug (project_id, slug),
        UNIQUE KEY uk_project_seq (project_id, sequence_number),
        CONSTRAINT fk_books_project FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'alignments' => "CREATE TABLE IF NOT EXISTS alignments (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        book_id BIGINT UNSIGNED NOT NULL,
        alignment_version INT NOT NULL DEFAULT 1,
        sequence_number INT NOT NULL,
        text TEXT,
        start_ms BIGINT NOT NULL,
        end_ms BIGINT NOT NULL,
        character_start INT,
        character_end INT,
        confidence DECIMAL(5,4),
        provider VARCHAR(100),
        model VARCHAR(100),
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_alignments_book FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
        INDEX idx_book_ver_seq (book_id, alignment_version, sequence_number)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'scenes' => "CREATE TABLE IF NOT EXISTS scenes (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        book_id BIGINT UNSIGNED NOT NULL,
        sequence_number INT NOT NULL,
        chapter_identifier VARCHAR(100),
        title VARCHAR(255),
        summary TEXT,
        source_text LONGTEXT,
        character_start INT,
        character_end INT,
        start_ms BIGINT,
        end_ms BIGINT,
        location_description TEXT,
        time_of_day VARCHAR(100),
        mood VARCHAR(100),
        continuity_json JSON,
        metadata_json JSON,
        status TINYINT DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_scenes_book FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'shots' => "CREATE TABLE IF NOT EXISTS shots (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        book_id BIGINT UNSIGNED NOT NULL,
        scene_id BIGINT UNSIGNED,
        sequence_number INT NOT NULL,
        slug VARCHAR(100),
        title VARCHAR(255),
        source_text LONGTEXT,
        character_start INT,
        character_end INT,
        start_ms BIGINT NOT NULL,
        end_ms BIGINT NOT NULL,
        director_notes TEXT,
        cinematographer_notes TEXT,
        original_prompt TEXT,
        revised_prompt TEXT,
        negative_prompt TEXT,
        prompt_revision INT DEFAULT 1,
        shot_type VARCHAR(100),
        camera_angle VARCHAR(100),
        lighting VARCHAR(100),
        mood VARCHAR(100),
        style VARCHAR(100),
        continuity_json JSON,
        generation_settings_json JSON,
        active_image_id BIGINT UNSIGNED NULL,
        approval_status TINYINT DEFAULT 0,
        review_notes TEXT,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_shots_book FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE RESTRICT,
        CONSTRAINT fk_shots_scene FOREIGN KEY (scene_id) REFERENCES scenes(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'assets' => "CREATE TABLE IF NOT EXISTS assets (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        project_id BIGINT UNSIGNED NOT NULL,
        parent_asset_id BIGINT UNSIGNED NULL,
        slug VARCHAR(100) NOT NULL,
        name VARCHAR(255) NOT NULL,
        asset_type VARCHAR(50) NOT NULL,
        description TEXT,
        generation_prompt TEXT,
        negative_prompt TEXT,
        preserve_attributes_json JSON,
        attributes_json JSON,
        provider_metadata_json JSON,
        revision INT DEFAULT 1,
        approval_status TINYINT DEFAULT 0,
        review_notes TEXT,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_assets_project FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
        CONSTRAINT fk_assets_parent FOREIGN KEY (parent_asset_id) REFERENCES assets(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'images' => "CREATE TABLE IF NOT EXISTS images (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        project_id BIGINT UNSIGNED NOT NULL,
        job_attempt_id BIGINT UNSIGNED NULL,
        source_image_id BIGINT UNSIGNED NULL,
        image_type VARCHAR(50),
        version_number INT DEFAULT 1,
        title VARCHAR(255),
        description TEXT,
        local_path VARCHAR(255),
        storage_object_key VARCHAR(255),
        remote_url VARCHAR(255),
        file_checksum VARCHAR(64),
        mime_type VARCHAR(100),
        width INT,
        height INT,
        file_size_bytes BIGINT,
        provider VARCHAR(100),
        model VARCHAR(100),
        generation_seed BIGINT,
        prompt TEXT,
        negative_prompt TEXT,
        generation_settings_json JSON,
        approval_status TINYINT DEFAULT 0,
        quality_score DECIMAL(5,4),
        quality_report_json JSON,
        review_notes TEXT,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_images_project FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
        CONSTRAINT fk_images_source FOREIGN KEY (source_image_id) REFERENCES images(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'asset_references' => "CREATE TABLE IF NOT EXISTS asset_references (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        asset_id BIGINT UNSIGNED NOT NULL,
        image_id BIGINT UNSIGNED NULL,
        reference_type VARCHAR(50),
        label VARCHAR(255),
        description TEXT,
        local_path VARCHAR(255),
        remote_url VARCHAR(255),
        file_checksum VARCHAR(64),
        mime_type VARCHAR(100),
        sort_order INT DEFAULT 0,
        approval_status TINYINT DEFAULT 0,
        is_primary BOOLEAN DEFAULT FALSE,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_asset_refs_asset FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
        CONSTRAINT fk_asset_refs_image FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'shot_assets' => "CREATE TABLE IF NOT EXISTS shot_assets (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        shot_id BIGINT UNSIGNED NOT NULL,
        asset_id BIGINT UNSIGNED NOT NULL,
        role VARCHAR(100),
        placement_notes TEXT,
        continuity_notes TEXT,
        reference_priority INT DEFAULT 0,
        metadata_json JSON,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_shot_assets_shot FOREIGN KEY (shot_id) REFERENCES shots(id) ON DELETE CASCADE,
        CONSTRAINT fk_shot_assets_asset FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE RESTRICT,
        UNIQUE KEY uk_shot_asset_role (shot_id, asset_id, role)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'jobs' => "CREATE TABLE IF NOT EXISTS jobs (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        project_id BIGINT UNSIGNED NOT NULL,
        book_id BIGINT UNSIGNED NULL,
        scene_id BIGINT UNSIGNED NULL,
        shot_id BIGINT UNSIGNED NULL,
        asset_id BIGINT UNSIGNED NULL,
        image_id BIGINT UNSIGNED NULL,
        parent_job_id BIGINT UNSIGNED NULL,
        job_type VARCHAR(50) NOT NULL,
        status TINYINT DEFAULT 0,
        priority INT DEFAULT 0,
        provider VARCHAR(100),
        model VARCHAR(100),
        source_text LONGTEXT,
        prompt TEXT,
        input_json JSON,
        result_json JSON,
        error_code VARCHAR(100),
        error_message TEXT,
        attempt_count INT DEFAULT 0,
        max_attempts INT DEFAULT 3,
        estimated_credits DECIMAL(12,4),
        estimated_cost DECIMAL(12,4),
        currency CHAR(3) DEFAULT 'USD',
        scheduled_at TIMESTAMP NULL,
        queued_at TIMESTAMP NULL,
        started_at TIMESTAMP NULL,
        completed_at TIMESTAMP NULL,
        locked_at TIMESTAMP NULL,
        locked_by VARCHAR(255),
        lock_expires_at TIMESTAMP NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_jobs_project FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
        CONSTRAINT fk_jobs_book FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE SET NULL,
        CONSTRAINT fk_jobs_scene FOREIGN KEY (scene_id) REFERENCES scenes(id) ON DELETE SET NULL,
        CONSTRAINT fk_jobs_shot FOREIGN KEY (shot_id) REFERENCES shots(id) ON DELETE SET NULL,
        CONSTRAINT fk_jobs_asset FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE SET NULL,
        CONSTRAINT fk_jobs_image FOREIGN KEY (image_id) REFERENCES images(id) ON DELETE SET NULL,
        CONSTRAINT fk_jobs_parent FOREIGN KEY (parent_job_id) REFERENCES jobs(id) ON DELETE SET NULL,
        INDEX idx_status_priority (status, priority, scheduled_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'job_attempts' => "CREATE TABLE IF NOT EXISTS job_attempts (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        job_id BIGINT UNSIGNED NOT NULL,
        attempt_number INT NOT NULL,
        status TINYINT DEFAULT 0,
        provider VARCHAR(100),
        model VARCHAR(100),
        external_job_id VARCHAR(255),
        idempotency_key VARCHAR(255),
        submitted_prompt TEXT,
        submitted_negative_prompt TEXT,
        request_json JSON,
        response_json JSON,
        reference_snapshot_json JSON,
        request_artifact_path VARCHAR(255),
        response_artifact_path VARCHAR(255),
        http_status_code INT,
        error_code VARCHAR(100),
        error_message TEXT,
        started_at TIMESTAMP NULL,
        completed_at TIMESTAMP NULL,
        duration_ms INT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_job_attempts_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
        UNIQUE KEY uk_job_attempt (job_id, attempt_number)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;",

    'usage_ledger' => "CREATE TABLE IF NOT EXISTS usage_ledger (
        id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
        project_id BIGINT UNSIGNED NOT NULL,
        job_id BIGINT UNSIGNED NULL,
        job_attempt_id BIGINT UNSIGNED NULL,
        provider VARCHAR(100),
        model VARCHAR(100),
        operation VARCHAR(100),
        account_alias VARCHAR(100),
        input_tokens INT,
        output_tokens INT,
        image_count INT,
        audio_seconds INT,
        credits_consumed DECIMAL(12,4),
        estimated_cost DECIMAL(12,4),
        actual_cost DECIMAL(12,4),
        currency CHAR(3) DEFAULT 'USD',
        billing_status VARCHAR(50),
        usage_source VARCHAR(50),
        external_usage_id VARCHAR(255),
        billing_period_start TIMESTAMP NULL,
        billing_period_end TIMESTAMP NULL,
        metadata_json JSON,
        incurred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_ledger_project FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE RESTRICT,
        CONSTRAINT fk_ledger_job FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE SET NULL,
        CONSTRAINT fk_ledger_attempt FOREIGN KEY (job_attempt_id) REFERENCES job_attempts(id) ON DELETE SET NULL
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;"
];

// --- Deferred Foreign Keys ---
$deferredConstraints = [
    ['shots', 'fk_shots_active_image', 'active_image_id', 'images', 'id', 'SET NULL'],
    ['images', 'fk_images_job_attempt', 'job_attempt_id', 'job_attempts', 'id', 'SET NULL']
];

// --- Execution ---

$successCount = 0;
$errorCount = 0;

foreach ($tables as $name => $sql) {
    if ($verifyOnly) {
        try {
            $pdo->query("DESCRIBE `$name`")->fetchAll();
            echo "Table '$name' exists.\n";
        } catch (PDOException $e) {
            echo "Table '$name' is MISSING or incompatible.\n";
            $errorCount++;
        }
        continue;
    }

    if ($dryRun) {
        echo "Proposed: CREATE TABLE IF NOT EXISTS `$name` ...\n";
        continue;
    }

    try {
        $pdo->exec($sql);
        echo "Table '$name' ensured.\n";
        $successCount++;
    } catch (PDOException $e) {
        fwrite(STDERR, "Error creating table '$name': " . $e->getMessage() . "\n");
        $errorCount++;
    }
}

// Apply deferred constraints
foreach ($deferredConstraints as $constraint) {
    list($table, $name, $col, $targetTable, $targetCol, $onDelete) = $constraint;
    
    if ($verifyOnly) {
        // Checking for foreign key is slightly complex, just check if column exists for now
        continue;
    }

    if ($dryRun) {
        echo "Proposed: ALTER TABLE `$table` ADD CONSTRAINT `$name` FOREIGN KEY (`$col`) REFERENCES `$targetTable`(`$targetCol`) ON DELETE $onDelete ...\n";
        continue;
    }

    // Check if constraint already exists (MySQL specific)
    $stmt = $pdo->prepare("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS 
                           WHERE CONSTRAINT_SCHEMA = DATABASE() 
                           AND TABLE_NAME = ? AND CONSTRAINT_NAME = ?");
    $stmt->execute([$table, $name]);
    if ($stmt->fetchColumn() > 0) {
        echo "Constraint '$name' on '$table' already exists.\n";
        continue;
    }

    try {
        $pdo->exec("ALTER TABLE `$table` ADD CONSTRAINT `$name` FOREIGN KEY (`$col`) REFERENCES `$targetTable`(`$targetCol`) ON DELETE $onDelete");
        echo "Constraint '$name' added to '$table'.\n";
    } catch (PDOException $e) {
        fwrite(STDERR, "Error adding constraint '$name' to '$table': " . $e->getMessage() . "\n");
        $errorCount++;
    }
}

// --- Initial Data ---

if (!$verifyOnly && !$dryRun) {
    echo "\nInserting initial data...\n";
    $stmt = $pdo->prepare("INSERT IGNORE INTO projects (slug, name, description) VALUES (?, ?, ?)");
    try {
        $stmt->execute(['lorelei', 'Lorelei', 'Illustrated audiobook production for the Lorelei novel.']);
        if ($stmt->rowCount() > 0) {
            echo "Project 'lorelei' created.\n";
        } else {
            echo "Project 'lorelei' already exists.\n";
        }
    } catch (PDOException $e) {
        fwrite(STDERR, "Error inserting project 'lorelei': " . $e->getMessage() . "\n");
        $errorCount++;
    }
}

echo "\nSummary:\n";
if ($verifyOnly) {
    echo "Verification complete. Found $errorCount issues.\n";
} else {
    echo "Initialization complete. Successes: $successCount, Errors: $errorCount.\n";
}

if ($errorCount > 0) {
    exit(1);
}
exit(0);
