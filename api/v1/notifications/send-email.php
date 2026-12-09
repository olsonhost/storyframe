<?php
require_once __DIR__ . '/../db.php';

header('Content-Type: application/json');

if (session_status() === PHP_SESSION_NONE) session_start();

// Basic admin check (simplistic)
if (!isset($_SESSION['user_id'])) {
    http_response_code(401);
    echo json_encode(['success' => false, 'error' => 'Unauthorized']);
    exit;
}

$input = json_decode(file_get_contents('php://input'), true);
$title = $input['title'] ?? '';
$series_id = $input['series_id'] ?? '';
$chapter_id = $input['chapter_id'] ?? '';

$sender = $_ENV['MAIL_SENDER'] ?? 'admin@atomicflix.com';
$replyTo = $_ENV['MAIL_REPLY_TO'] ?? 'atomixflix@gmail.com';

try {
    $pdo = getDbConnection();
    $stmt = $pdo->query("SELECT email FROM email_subscribers");
    $subscribers = $stmt->fetchAll(PDO::FETCH_COLUMN);

    if (empty($subscribers)) {
        echo json_encode(['success' => true, 'message' => 'No subscribers to notify']);
        exit;
    }

    $subject = "New Content on AtomicFlix: $title";
    $watchUrl = "https://atomicflix.com/watch.php?series=$series_id&chapter=$chapter_id";
    $message = "Hello!\n\nA new episode has been added: $title\n\nWatch it here: $watchUrl\n\nStay retro,\nThe AtomicFlix Team";

    $headers = "From: $sender\r\n" .
               "Reply-To: $replyTo\r\n" .
               "X-Mailer: PHP/" . phpversion();

    $count = 0;
    foreach ($subscribers as $email) {
        if (mail($email, $subject, $message, $headers)) {
            $count++;
        }
    }

    echo json_encode(['success' => true, 'sent_count' => $count]);
} catch (Exception $e) {
    echo json_encode(['success' => false, 'error' => 'Database error']);
}
