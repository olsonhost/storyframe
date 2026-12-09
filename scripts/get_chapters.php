<?php
require_once __DIR__ . '/../api/v1/db.php';
$isDev = (isset($argv[1]) && $argv[1] === 'dev');
$pdo = getDbConnection($isDev);
$chapters = $pdo->query("SELECT series_id, id, number FROM chapters")->fetchAll(PDO::FETCH_ASSOC);
echo json_encode($chapters);
?>
