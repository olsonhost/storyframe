<?php
/**
 * scripts/backfill_dates.php
 *
 * Retroactively assigns values to the date_added field.
 * 1. Tries to get the actual file date from the Digital Ocean CDN via HTTP HEAD.
 * 2. If headers fail, applies a "best guess" based on series/chapter order.
 * 3. Updates the series table to match the latest chapter date.
 */

require_once __DIR__ . '/../api/v1/db.php';

$isProd = in_array('--prod', $argv);

try {
    // Pass false to getDbConnection if --prod is used, otherwise true to use dev
    $pdo = getDbConnection($isProd ? false : true);
} catch (Exception $e) {
    die("Database connection failed: " . $e->getMessage());
}

if ($isProd) {
    echo "Starting backfill process on PRODUCTION database...\n";
} else {
    echo "Starting backfill process on DEVELOPMENT database (default)...\n";
    echo "Use --prod to target the production database.\n";
}

// 1. Fetch all chapters
// We sort by series_id and number descending so that the "most recent"
// (highest ID/Number) comes first in our processing loop.
$stmt = $pdo->query("SELECT series_id, id, number, video FROM chapters ORDER BY series_id DESC, number DESC");
$chapters = $stmt->fetchAll();

$now = time();
$count = 0;

foreach ($chapters as $index => $chapter) {
    $videoUrl = $chapter['video'];
    $finalDate = null;

    // Attempt to get date from CDN Headers
    if ($videoUrl && filter_var($videoUrl, FILTER_VALIDATE_URL)) {
        echo "Checking headers for {$chapter['series_id']} / {$chapter['id']}... ";

        // Use a HEAD request context to be fast (doesn't download the file)
        $context = stream_context_create([
            'http' => [
                'method' => 'HEAD',
                'timeout' => 5,
                'header' => "User-Agent: AtomicFlix-Backfiller/1.0\r\n"
            ]
        ]);

        $headers = @get_headers($videoUrl, 1, $context);

        // Check for Last-Modified (case-insensitive)
        $lastModified = $headers['Last-Modified'] ?? $headers['last-modified'] ?? null;
        if (is_array($lastModified)) $lastModified = end($lastModified);

        if ($lastModified) {
            $ts = strtotime($lastModified);
            if ($ts) {
                $finalDate = date('Y-m-d H:i:s', $ts);
                echo "Found CDN Date: $finalDate\n";
            }
        }
    }

    // Fallback: Best Guess logic
    // If no header found, we subtract 1 minute for each position in the list.
    // This ensures that chapters with higher IDs/Numbers are "newer" than others.
    if (!$finalDate) {
        $finalDate = date('Y-m-d H:i:s', $now - ($index * 60));
        echo "Fallback applied: $finalDate\n";
    }

    // Update the chapter
    $update = $pdo->prepare("UPDATE chapters SET date_added = ? WHERE series_id = ? AND id = ?");
    $update->execute([$finalDate, $chapter['series_id'], $chapter['id']]);
    $count++;
}

echo "\nProcessed $count chapters.\n";

// 2. Update Series table
// We set each series' date_added to the date of its most recent chapter.
// This ensures that when you update a series with a new episode,
// the whole series moves to the top of "New Content".
echo "Updating series table dates based on latest chapters...\n";
$pdo->exec("
    UPDATE series s
    SET date_added = (
        SELECT MAX(date_added)
        FROM chapters c
        WHERE c.series_id = s.id
    )
    WHERE EXISTS (SELECT 1 FROM chapters c WHERE c.series_id = s.id)
");

echo "All updates complete.\n";