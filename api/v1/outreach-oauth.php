<?php
/**
 * Google OAuth Handler for Creator Outreach
 */
require_once __DIR__ . '/../../vendor/autoload.php';
require_once __DIR__ . '/db.php';

session_start();

/**
 * Helper to encrypt token
 */
function outreachEncrypt($data, $key) {
    $ivLength = openssl_cipher_iv_length('aes-256-cbc');
    $iv = openssl_random_pseudo_bytes($ivLength);
    $encrypted = openssl_encrypt($data, 'aes-256-cbc', $key, 0, $iv);
    return base64_encode($iv . $encrypted);
}

/**
 * Get Google Client
 */
function getGoogleClient() {
    $client = new Google\Client();
    $client->setClientId($_ENV['GOOGLE_CLIENT_ID'] ?? '');
    $client->setClientSecret($_ENV['GOOGLE_CLIENT_SECRET'] ?? '');
    $client->setRedirectUri($_ENV['GOOGLE_REDIRECT_URI'] ?? '');
    $client->addScope(Google\Service\Gmail::GMAIL_COMPOSE);
    $client->addScope(Google\Service\Gmail::GMAIL_SEND);
    $client->addScope("email");
    $client->addScope("profile");
    $client->setAccessType('offline');
    $client->setPrompt('select_account consent');
    return $client;
}

try {
    $pdo = getDbConnection();

    // Check if user is logged in and is admin
    if (!isset($_SESSION['user_id'])) {
        header('Content-Type: application/json');
        http_response_code(401);
        echo json_encode(['status' => 'error', 'message' => 'Unauthorized']);
        exit;
    }

    $stmt = $pdo->prepare("SELECT role FROM users WHERE id = ?");
    $stmt->execute([$_SESSION['user_id']]);
    $user = $stmt->fetch();

    if (!$user || $user['role'] !== 'admin') {
        header('Content-Type: application/json');
        http_response_code(403);
        echo json_encode(['status' => 'error', 'message' => 'Forbidden']);
        exit;
    }

    $client = getGoogleClient();

    if (isset($_GET['code'])) {
        // Callback from Google
        $token = $client->fetchAccessTokenWithAuthCode($_GET['code']);
        
        if (isset($token['error'])) {
            die("Error fetching token: " . ($token['error_description'] ?? $token['error']));
        }

        $client->setAccessToken($token);
        $oauth2 = new Google\Service\Oauth2($client);
        $userInfo = $oauth2->userinfo->get();
        $email = $userInfo->email;

        $encryptionKey = $_ENV['TOKEN_ENCRYPTION_KEY'] ?? 'default_key_change_me';
        $encryptedToken = outreachEncrypt(json_encode($token), $encryptionKey);
        
        $expiresIn = $token['expires_in'] ?? 3600;
        $expiresAt = date('Y-m-d H:i:s', time() + $expiresIn);

        // We only support one connected account for the site owner for now
        // Delete any existing tokens first or use a single row
        $pdo->exec("DELETE FROM creator_outreach_gmail_tokens");

        $stmt = $pdo->prepare("INSERT INTO creator_outreach_gmail_tokens (google_email, encrypted_token, scopes, token_expires_at, created_at, updated_at) 
            VALUES (?, ?, ?, ?, NOW(), NOW())");
        
        $stmt->execute([
            $email,
            $encryptedToken,
            implode(' ', $client->getScopes()),
            $expiresAt
        ]);

        // Redirect back to admin outreach page
        header("Location: /admin.php?page=creator-outreach&connected=true");
        exit;

    } elseif (isset($_GET['start'])) {
        // Start OAuth flow
        $authUrl = $client->createAuthUrl();
        header("Location: " . $authUrl);
        exit;
    } else {
        header('Content-Type: application/json');
        echo json_encode(['status' => 'error', 'message' => 'Invalid request']);
    }

} catch (Exception $e) {
    error_log("Outreach OAuth Error: " . $e->getMessage());
    die("An error occurred during OAuth: " . $e->getMessage());
}
