<?php
/**
 * AtomicFlix Database Import Bridge
 * Reads a JSON file and performs upserts for series and chapters.
 */

require_once __DIR__ . '/../api/v1/db.php';

if ($argc < 2) {
    die("Usage: php scripts/db_import.php <json_file> [dev|prod]\n");
}

$jsonFile = $argv[1];
$isDev = (isset($argv[2]) && $argv[2] === 'dev');

if (!file_exists($jsonFile)) {
    die("Error: JSON file not found: $jsonFile\n");
}

$data = json_decode(file_get_contents($jsonFile), true);
if (!$data) {
    die("Error: Invalid JSON in $jsonFile\n");
}

try {
    $pdo = getDbConnection($isDev);
} catch (Exception $e) {
    die("Database Connection Error: " . $e->getMessage() . "\n");
}

echo "Starting database import...\n";

// 1. Process Series
if (isset($data['series'])) {
    foreach ($data['series'] as $s) {
        echo "Upserting series: {$s['id']}\n";
        
        // Check if exists
        $stmt = $pdo->prepare("SELECT id FROM series WHERE id = ?");
        $stmt->execute([$s['id']]);
        $exists = $stmt->fetch();
        
        if ($exists) {
            // Update
            $sql = "UPDATE series SET 
                    title = ?, author = ?, sourceEra = ?, description = ?, 
                    longDescription = ?, poster = ?, banner = ?, genre = ?, 
                    status = ?, type = ?, chapterCount = ?, featured = ?, 
                    sortOrder = ?, tags = ?
                    WHERE id = ?";
            $params = [
                $s['title'], $s['author'], $s['sourceEra'], $s['description'],
                $s['longDescription'], $s['poster'], $s['banner'], $s['genre'],
                $s['status'], $s['type'], $s['chapterCount'], $s['featured'] ? 1 : 0,
                $s['sortOrder'], json_encode($s['tags']), $s['id']
            ];
        } else {
            // Insert
            $sql = "INSERT INTO series (
                        id, title, author, sourceEra, description, 
                        longDescription, poster, banner, genre, 
                        status, type, chapterCount, featured, 
                        sortOrder, tags
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)";
            $params = [
                $s['id'], $s['title'], $s['author'], $s['sourceEra'], $s['description'],
                $s['longDescription'], $s['poster'], $s['banner'], $s['genre'],
                $s['status'], $s['type'], $s['chapterCount'], $s['featured'] ? 1 : 0,
                $s['sortOrder'], json_encode($s['tags'])
            ];
        }
        
        $pdo->prepare($sql)->execute($params);
    }
}

// 2. Process Chapters
if (isset($data['chapters'])) {
    foreach ($data['chapters'] as $c) {
        echo "Inserting chapter: {$c['series_id']}:{$c['id']}\n";
        
        // Insert
        $sql = "INSERT INTO chapters (
                    id, series_id, number, title, description, 
                    runtime, thumbnail, video, posterFrame, airLabel, 
                    isPublished, playbackSpeed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)";
        $params = [
            $c['id'], $c['series_id'], $c['number'], $c['title'], $c['description'],
            $c['runtime'], $c['thumbnail'], $c['video'], $c['posterFrame'], $c['airLabel'],
            $c['isPublished'] ? 1 : 0, $c['playbackSpeed'] ?? 1.0
        ];
        
        $pdo->prepare($sql)->execute($params);
    }
}

echo "Import complete.\n";
