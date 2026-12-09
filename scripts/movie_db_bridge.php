<?php
require_once __DIR__ . '/../api/v1/db.php';

$action = $argv[1] ?? '';
$pdo = getDbConnection(true);

switch ($action) {
    case 'get_pending':
        $stmt = $pdo->query("SELECT * FROM movies WHERE `get` = 1 AND `got` = 0");
        echo json_encode($stmt->fetchAll());
        break;

    case 'mark_got':
        $id = $argv[2] ?? 0;
        $stmt = $pdo->prepare("UPDATE movies SET `got` = 1 WHERE id = ?");
        $stmt->execute([$id]);
        echo "OK";
        break;

    case 'get_next_number':
        $series_id = $argv[2] ?? '';
        $stmt = $pdo->prepare("SELECT MAX(number) as max_num FROM chapters WHERE series_id = ?");
        $stmt->execute([$series_id]);
        $result = $stmt->fetch();
        echo (int)($result['max_num'] ?? 0) + 1;
        break;

    case 'get_chapters_needing_assets':
        $stmt = $pdo->query("SELECT * FROM chapters WHERE thumbnail LIKE '%cover.jpg' OR thumbnail IS NULL OR thumbnail = ''");
        echo json_encode($stmt->fetchAll());
        break;

    case 'update_chapter_assets':
        $id = $argv[2] ?? '';
        $series_id = $argv[3] ?? '';
        $thumbnail = $argv[4] ?? '';
        $posterFrame = $argv[5] ?? '';
        $stmt = $pdo->prepare("UPDATE chapters SET thumbnail = ?, posterFrame = ? WHERE id = ? AND series_id = ?");
        $stmt->execute([$thumbnail, $posterFrame, $id, $series_id]);
        echo "OK";
        break;

    case 'get_tbd_movies':
        $stmt = $pdo->query("SELECT id, pdm_link FROM movies WHERE description = 'TBD'");
        echo json_encode($stmt->fetchAll(PDO::FETCH_ASSOC));
        break;

    case 'update_movie_metadata':
        // Usage: php movie_db_bridge.php update_movie_metadata <id> <description> <image_link> <image_alt> <class>
        $id = $argv[2] ?? 0;
        $description = $argv[3] ?? '';
        $image_link = $argv[4] ?? '';
        $image_alt = $argv[5] ?? '';
        $class = $argv[6] ?? '';
        $stmt = $pdo->prepare("UPDATE movies SET description = ?, image_link = ?, image_alt = ?, class = ? WHERE id = ?");
        $stmt->execute([$description, $image_link, $image_alt, $class, $id]);
        echo "OK";
        break;

    case 'update_movie_chapter_id':
        $id = $argv[2] ?? 0;
        $chapter_id = $argv[3] ?? '';
        $stmt = $pdo->prepare("UPDATE movies SET chapter_id = ? WHERE id = ?");
        $stmt->execute([$chapter_id, $id]);
        echo "OK";
        break;

    case 'check_series_exists':
        $series_id = $argv[2] ?? '';
        $stmt = $pdo->prepare("SELECT COUNT(*) FROM series WHERE id = ?");
        $stmt->execute([$series_id]);
        echo $stmt->fetchColumn() > 0 ? "EXISTS" : "NOT_FOUND";
        break;

    default:
        die("Usage: php movie_db_bridge.php <get_pending|mark_got <id>|get_next_number <series_id>|get_chapters_needing_assets|update_chapter_assets <id> <series_id> <thumbnail> <posterFrame>|get_tbd_movies|update_movie_metadata <id> <description> <image_link> <image_alt> <class>|update_movie_chapter_id <id> <chapter_id>|check_series_exists <series_id>>\n");
}
