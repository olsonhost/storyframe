<?php
require_once 'api/v1/db.php';

try {
    $pdo = getDbConnection();
    $tables = ['blit_videos', 'blitz_videos', 'chapters', 'featured_items', 'series', 'users', 'comments', 'replies', 'reviews', 'social_links'];
    $schema = [];

    foreach ($tables as $table) {
        try {
            $stmt = $pdo->query("DESCRIBE `$table` ");
            $schema[$table] = $stmt->fetchAll(PDO::FETCH_ASSOC);
        } catch (Exception $e) {
            $schema[$table] = "Error: " . $e->getMessage();
        }
    }

    echo json_encode($schema, JSON_PRETTY_PRINT);
} catch (Exception $e) {
    echo "Connection failed: " . $e->getMessage();
}
