<?php
/**
 * AtomicFlix Maintenance Mode Check
 */
require_once __DIR__ . '/db.php';

if (session_status() === PHP_SESSION_NONE) {
    session_start();
}

try {
    $pdo = getDbConnection();
    $stmt = $pdo->query("SELECT is_maintenance_mode FROM site_settings LIMIT 1");
    $siteSettings = $stmt->fetch();

    if ($siteSettings && $siteSettings['is_maintenance_mode']) {
        // Check if current user is admin
        $isAdmin = false;
        if (isset($_SESSION['user_id'])) {
            $stmt = $pdo->prepare("SELECT role, is_banned FROM users WHERE id = ?");
            $stmt->execute([$_SESSION['user_id']]);
            $user = $stmt->fetch();
            if ($user && $user['role'] === 'admin' && !$user['is_banned']) {
                $isAdmin = true;
            }
        }
        
        if (!$isAdmin) {
            $currentPage = basename($_SERVER['PHP_SELF']);
            $allowedPages = ['login.php', 'maintenance.php', 'admin.php'];
            
            if (!in_array($currentPage, $allowedPages)) {
                header('Location: maintenance.php');
                exit;
            }
        }
    }
} catch (Exception $e) {
    // If DB fails, we don't want to block the whole site if we can't check maintenance mode
    // but in this project, most things fail if DB is down anyway.
}
