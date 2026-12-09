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
$chapter_id = $input['chapter_id'] ?? '';
$series_id = $input['series_id'] ?? '';
$title = $input['title'] ?? 'New content available!';

$app_id = $_ENV['ONESIGNAL_APP_ID'] ?? '';
$api_key = $_ENV['ONESIGNAL_REST_API_KEY'] ?? '';

if (empty($app_id) || empty($api_key) || $api_key === 'YOUR_REST_API_KEY_HERE') {
    echo json_encode(['success' => false, 'error' => 'OneSignal not configured in .env']);
    exit;
}

$content = [
    "en" => "New episode: $title"
];

$url = "https://atomicflix.com/watch.php?series=$series_id&chapter=$chapter_id";

$fields = [
    'app_id' => $app_id,
    'included_segments' => ['All'],
    'data' => ["chapter_id" => $chapter_id, "series_id" => $series_id],
    'contents' => $content,
    'url' => $url
];

$fields = json_encode($fields);

$ch = curl_init();
curl_setopt($ch, CURLOPT_URL, "https://onesignal.com/api/v1/notifications");
curl_setopt($ch, CURLOPT_HTTPHEADER, [
    'Content-Type: application/json; charset=utf-8',
    'Authorization: Basic ' . $api_key
]);
curl_setopt($ch, CURLOPT_RETURNTRANSFER, TRUE);
curl_setopt($ch, CURLOPT_HEADER, FALSE);
curl_setopt($ch, CURLOPT_POST, TRUE);
curl_setopt($ch, CURLOPT_POSTFIELDS, $fields);
curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, FALSE);

$response = curl_exec($ch);
curl_close($ch);

$resData = json_decode($response, true);

if (isset($resData['id'])) {
    echo json_encode(['success' => true, 'onesignal_id' => $resData['id']]);
} else {
    echo json_encode(['success' => false, 'error' => 'OneSignal error', 'details' => $resData]);
}
