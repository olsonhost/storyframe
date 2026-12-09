<?php
/**
 * AtomicFlix API Router
 * Handles database-backed API requests.
 */

// Set response header to JSON
header('Content-Type: application/json');

// Include database connection
require_once __DIR__ . '/db.php';

// Start session
session_start();

/**
 * Helper to log creator portal events
 */
function logCreatorEvent($message, $userId = null) {
    $timestamp = date('Y-m-d H:i:s');
    $logEntry = "[$timestamp] [User $userId] $message" . PHP_EOL;
    file_put_contents(__DIR__ . '/../../data/creator_portal.log', $logEntry, FILE_APPEND);
}

/**
 * MailHelper Stub
 */
class MailHelper {
    public static function send($to, $subject, $body) {
        // TODO: Implement SMTP integration
        // For now, we just log the attempt
        error_log("Mail attempt to $to: $subject");
        return true;
    }
    
    public static function notifyAdminNewSubmission($submissionId, $title) {
        $adminEmail = getenv('MAIL_SENDER') ?: 'admin@atomicflix.com';
        $subject = "New Creator Submission: $title";
        $body = "A new submission (#$submissionId) has been received: $title";
        return self::send($adminEmail, $subject, $body);
    }
}

/**
 * Helper to send JSON response and exit
 */
function sendResponse($data, $code = 200) {
    http_response_code($code);
    echo json_encode($data, JSON_PRETTY_PRINT);
    exit;
}

/**
 * Helper to get JSON input
 */
function getJsonInput() {
    return json_decode(file_get_contents('php://input'), true) ?? [];
}

/**
 * Helper to get Guest user ID
 */
function getGuestId($pdo) {
    static $guestId = null;
    if ($guestId === null) {
        $stmt = $pdo->prepare("SELECT id FROM users WHERE username = 'guest'");
        $stmt->execute();
        $guestId = $stmt->fetchColumn();
    }
    return $guestId;
}

/**
 * Helper to get current user ID (session or guest)
 */
function getCurrentUserId($pdo) {
    return $_SESSION['user_id'] ?? getGuestId($pdo);
}

/**
 * Helper to require authentication and check for ban
 */
function requireAuth($pdo, $message = 'Unauthorized') {
    if (!isset($_SESSION['user_id'])) {
        sendResponse(['status' => 'error', 'message' => $message], 401);
    }
    
    $userId = $_SESSION['user_id'];
    $stmt = $pdo->prepare("SELECT username, is_banned FROM users WHERE id = ?");
    $stmt->execute([$userId]);
    $user = $stmt->fetch();
    
    if (!$user || $user['username'] === 'guest') {
        sendResponse(['status' => 'error', 'message' => $message], 401);
    }
    
    if ($user['is_banned']) {
        session_destroy();
        sendResponse(['status' => 'error', 'message' => 'User is banned'], 403);
    }
    
    return $userId;
}

/**
 * Helper to require admin role
 */
function requireAdmin($pdo) {
    $userId = requireAuth($pdo);
    $stmt = $pdo->prepare("SELECT role FROM users WHERE id = ?");
    $stmt->execute([$userId]);
    $user = $stmt->fetch();
    if (!$user || $user['role'] !== 'admin') {
        sendResponse(['status' => 'error', 'message' => 'Forbidden'], 403);
    }
    return $userId;
}

function decodeBase64Image($imageData) {
    if (!is_string($imageData) || $imageData === '') {
        return null;
    }

    if (preg_match('/^data:image\/(png|jpeg|jpg);base64,(.+)$/i', $imageData, $matches)) {
        $imageData = $matches[2];
    }

    $imageData = str_replace(' ', '+', $imageData);
    $binary = base64_decode($imageData, true);

    return ($binary === false) ? null : $binary;
}

function saveSquareJpegThumbnail($binaryImage, $outputPath) {
    $srcImage = imagecreatefromstring($binaryImage);
    if ($srcImage === false) {
        return false;
    }

    $width = imagesx($srcImage);
    $height = imagesy($srcImage);
    $side = min($width, $height);

    $srcX = (int) floor(($width - $side) / 2);
    $srcY = (int) floor(($height - $side) / 2);

    $targetSize = 512;

    $squareImage = imagecreatetruecolor($targetSize, $targetSize);
    if ($squareImage === false) {
        imagedestroy($srcImage);
        return false;
    }

    imagecopyresampled($squareImage, $srcImage, 0, 0, $srcX, $srcY, $targetSize, $targetSize, $side, $side);
    $saved = imagejpeg($squareImage, $outputPath, 90);

    imagedestroy($squareImage);
    imagedestroy($srcImage);

    return $saved;
}

function escapeShellArgumentCrossPlatform($value) {
    $value = (string) $value;

    if (DIRECTORY_SEPARATOR === '\\') {
        return '"' . str_replace('"', '\\"', $value) . '"';
    }

    return escapeshellarg($value);
}

function captureSquareJpegFromVideo($videoSource, $timestampSeconds, &$errorMessage = null) {
    $errorMessage = null;

    if (!is_string($videoSource) || trim($videoSource) === '') {
        $errorMessage = 'Missing video source';
        return null;
    }

    $ffmpegPath = getenv('FFMPEG_PATH');
    if (!is_string($ffmpegPath) || trim($ffmpegPath) === '') {
        $ffmpegPath = 'ffmpeg';
    }

    $seekSeconds = max(0, (float) $timestampSeconds);
    $seekValue = number_format($seekSeconds, 3, '.', '');

    $tempBase = tempnam(sys_get_temp_dir(), 'thumbcap_');
    if ($tempBase === false) {
        $errorMessage = 'Failed to create temporary capture file';
        return null;
    }

    $tempImagePath = $tempBase . '.jpg';
    @unlink($tempBase);

    $cropAndScaleFilter = 'crop=min(iw\\,ih):min(iw\\,ih):(iw-min(iw\\,ih))/2:(ih-min(iw\\,ih))/2,scale=512:512';
    $command = sprintf(
        '%s -hide_banner -loglevel error -nostdin -ss %s -i %s -frames:v 1 -vf %s -q:v 2 -y %s 2>&1',
        escapeShellArgumentCrossPlatform($ffmpegPath),
        escapeShellArgumentCrossPlatform($seekValue),
        escapeShellArgumentCrossPlatform($videoSource),
        escapeShellArgumentCrossPlatform($cropAndScaleFilter),
        escapeShellArgumentCrossPlatform($tempImagePath)
    );

    $output = [];
    $exitCode = 0;
    exec($command, $output, $exitCode);

    if ($exitCode !== 0 || !is_file($tempImagePath) || filesize($tempImagePath) === 0) {
        @unlink($tempImagePath);

        $outputLines = array_filter(array_map('trim', $output));
        $errorMessage = !empty($outputLines) ? (string) end($outputLines) : 'ffmpeg failed to extract frame';
        return null;
    }

    $binaryImage = @file_get_contents($tempImagePath);
    @unlink($tempImagePath);

    if ($binaryImage === false || $binaryImage === '') {
        $errorMessage = 'Unable to read captured frame';
        return null;
    }

    return $binaryImage;
}

// Handle CORS
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, POST, PUT, DELETE, PATCH, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization');

// Handle preflight OPTIONS request
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit;
}

try {
    $pdo = getDbConnection();
} catch (Exception $e) {
    http_response_code(500);
    echo json_encode(['status' => 'error', 'message' => 'Database connection failed: ' . $e->getMessage()]);
    exit;
}

// Check for maintenance mode
$stmt = $pdo->query("SELECT is_maintenance_mode FROM site_settings LIMIT 1");
$siteSettings = $stmt->fetch();
if ($siteSettings && $siteSettings['is_maintenance_mode']) {
    $isAdmin = false;
    if (isset($_SESSION['user_id'])) {
        $stmt = $pdo->prepare("SELECT role, is_banned FROM users WHERE id = ?");
        $stmt->execute([$_SESSION['user_id']]);
        $user = $stmt->fetch();
        if ($user && $user['role'] === 'admin' && !$user['is_banned']) {
            $isAdmin = true;
        }
    }
    
    $requestUri = $_SERVER['REQUEST_URI'];
    $isLoginRequest = (strpos($requestUri, '/auth/login') !== false);
    
    if (!$isAdmin && !$isLoginRequest) {
        sendResponse(['status' => 'error', 'message' => 'Site is under maintenance'], 503);
    }
}

$requestMethod = $_SERVER['REQUEST_METHOD'];
$requestUri = $_SERVER['REQUEST_URI'];

// Extract the path from the URI
$apiPath = parse_url($requestUri, PHP_URL_PATH);
// Remove /api/v1/ prefix
$apiPath = preg_replace('/^\/api\/v1\//', '', $apiPath);
$apiPath = trim($apiPath, '/');

$parts = explode('/', $apiPath);
$resource = $parts[0] ?? '';
$id = $parts[1] ?? null;

// --- Auth Resource ---
if ($resource === 'auth') {
    $data = getJsonInput();
    if ($requestMethod === 'POST') {
        if ($id === 'register') {
            $username = $data['username'] ?? '';
            $password = $data['password'] ?? '';
            $email = $data['email'] ?? '';

            if (!$username || !$password || !$email) {
                sendResponse(['status' => 'error', 'message' => 'Missing required fields'], 400);
            }

            $stmt = $pdo->prepare("SELECT id FROM users WHERE username = ? OR email = ?");
            $stmt->execute([$username, $email]);
            if ($stmt->fetch()) {
                sendResponse(['status' => 'error', 'message' => 'Username or email already exists'], 409);
            }

            $hashedPassword = password_hash($password, PASSWORD_DEFAULT);
            $stmt = $pdo->prepare("INSERT INTO users (username, password, email) VALUES (?, ?, ?)");
            $stmt->execute([$username, $hashedPassword, $email]);
            $userId = $pdo->lastInsertId();

            // Default notification settings
            $stmt = $pdo->prepare("INSERT INTO notification_settings (user_id) VALUES (?)");
            $stmt->execute([$userId]);

            $_SESSION['user_id'] = $userId;
            sendResponse(['status' => 'success', 'message' => 'User registered successfully', 'user_id' => $userId]);
        } elseif ($id === 'login') {
            $username = $data['username'] ?? '';
            $password = $data['password'] ?? '';

            if (!$username || !$password) {
                sendResponse(['status' => 'error', 'message' => 'Missing username or password'], 400);
            }

            $stmt = $pdo->prepare("SELECT * FROM users WHERE username = ?");
            $stmt->execute([$username]);
            $user = $stmt->fetch();

            if ($user && password_verify($password, $user['password'])) {
                if ($user['is_banned']) {
                    sendResponse(['status' => 'error', 'message' => 'User is banned'], 403);
                }
                $_SESSION['user_id'] = $user['id'];
                unset($user['password']);
                sendResponse(['status' => 'success', 'message' => 'Login successful', 'user' => $user]);
            } else {
                sendResponse(['status' => 'error', 'message' => 'Invalid credentials'], 401);
            }
        } elseif ($id === 'logout') {
            session_destroy();
            sendResponse(['status' => 'success', 'message' => 'Logged out successfully']);
        } elseif ($id === 'forgot-password') {
            $email = $data['email'] ?? '';
            if (!$email) {
                sendResponse(['status' => 'error', 'message' => 'Email is required'], 400);
            }
            $stmt = $pdo->prepare("SELECT id FROM users WHERE email = ?");
            $stmt->execute([$email]);
            $user = $stmt->fetch();
            if ($user) {
                $token = bin2hex(random_bytes(32));
                $expires = date('Y-m-d H:i:s', strtotime('+1 hour'));
                $stmt = $pdo->prepare("INSERT INTO password_resets (user_id, token, expires_at) VALUES (?, ?, ?)");
                $stmt->execute([$user['id'], $token, $expires]);
                
                // In a real app, send an email. For now, just return the token.
                sendResponse(['status' => 'success', 'message' => 'Password reset triggered', 'token' => $token]);
            } else {
                sendResponse(['status' => 'success', 'message' => 'If that email exists, a reset link has been sent.']);
            }
        } elseif ($id === 'reset-password') {
            $token = $data['token'] ?? '';
            $newPassword = $data['password'] ?? '';
            if (!$token || !$newPassword) {
                sendResponse(['status' => 'error', 'message' => 'Token and password are required'], 400);
            }
            $stmt = $pdo->prepare("SELECT user_id FROM password_resets WHERE token = ? AND expires_at > NOW()");
            $stmt->execute([$token]);
            $reset = $stmt->fetch();
            if ($reset) {
                $hashedPassword = password_hash($newPassword, PASSWORD_DEFAULT);
                $stmt = $pdo->prepare("UPDATE users SET password = ? WHERE id = ?");
                $stmt->execute([$hashedPassword, $reset['user_id']]);
                
                $stmt = $pdo->prepare("DELETE FROM password_resets WHERE token = ?");
                $stmt->execute([$token]);
                
                sendResponse(['status' => 'success', 'message' => 'Password reset successful']);
            } else {
                sendResponse(['status' => 'error', 'message' => 'Invalid or expired token'], 400);
            }
        }
    }
}

// --- Creators Resource ---
if ($resource === 'creators') {
    $data = getJsonInput();
    
    if ($id === 'submit' && $requestMethod === 'POST') {
        $userId = getCurrentUserId($pdo);
        if (empty($data['title']) || empty($data['submission_type'])) {
            sendResponse(['status' => 'error', 'message' => 'Missing title or submission_type'], 400);
        }
        $stmt = $pdo->prepare("INSERT INTO creator_submissions (user_id, submission_type, title, creator_name, contact_email, project_type, genre, runtime, description, external_video_url, trailer_url, website_url, social_links, rights_confirmed, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)");
        $stmt->execute([
            $userId,
            $data['submission_type'],
            $data['title'],
            $data['creator_name'] ?? null,
            $data['contact_email'] ?? null,
            $data['project_type'] ?? null,
            $data['genre'] ?? null,
            $data['runtime'] ?? null,
            $data['description'] ?? null,
            $data['external_video_url'] ?? null,
            $data['trailer_url'] ?? null,
            $data['website_url'] ?? null,
            isset($data['social_links']) ? json_encode($data['social_links']) : null,
            !empty($data['rights_confirmed']) ? 1 : 0,
            isset($data['metadata']) ? json_encode($data['metadata']) : null
        ]);
        $submissionId = $pdo->lastInsertId();
        logCreatorEvent("New submission: {$data['submission_type']} - {$data['title']}", $userId);
        MailHelper::notifyAdminNewSubmission($submissionId, $data['title']);
        sendResponse(['status' => 'success', 'message' => 'Submission received', 'submission_id' => $submissionId]);

    } elseif ($id === 'my-submissions' && $requestMethod === 'GET') {
        $userId = requireAuth($pdo);
        $stmt = $pdo->prepare("SELECT * FROM creator_submissions WHERE user_id = ? ORDER BY created_at DESC");
        $stmt->execute([$userId]);
        $submissions = $stmt->fetchAll();
        foreach($submissions as &$s) {
            $s['social_links'] = json_decode($s['social_links'] ?? '[]', true);
            $s['metadata_json'] = json_decode($s['metadata_json'] ?? '[]', true);
            
            $fStmt = $pdo->prepare("SELECT * FROM creator_submission_files WHERE submission_id = ?");
            $fStmt->execute([$s['id']]);
            $s['files'] = $fStmt->fetchAll();
        }
        sendResponse($submissions);

    } elseif ($id === 'upload' && $requestMethod === 'POST') {
        $userId = requireAuth($pdo);
        if (!isset($_FILES['file'])) {
            sendResponse(['status' => 'error', 'message' => 'No file uploaded'], 400);
        }
        $file = $_FILES['file'];
        $submissionId = $_POST['submission_id'] ?? null;
        $category = $_POST['category'] ?? 'general';
        
        $allowedExtensions = ['mp4', 'mkv', 'mov', 'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'zip'];
        $ext = strtolower(pathinfo($file['name'], PATHINFO_EXTENSION));
        if (!in_array($ext, $allowedExtensions)) {
            sendResponse(['status' => 'error', 'message' => 'Unsupported file type'], 400);
        }

        $storedName = bin2hex(random_bytes(16)) . '.' . $ext;
        $targetDir = __DIR__ . '/../../uploads/creators/';
        if (!is_dir($targetDir)) mkdir($targetDir, 0775, true);
        
        $targetPath = $targetDir . $storedName;
        if (move_uploaded_file($file['tmp_name'], $targetPath)) {
            
            // --- DigitalOcean Spaces Upload ---
            $s3Key = "uploads/creators/" . $storedName;
            $pythonScript = realpath(__DIR__ . '/../../scripts/upload.py');
            $localFilePath = realpath($targetPath);
            $bucket = 'atomicflix';
            
            // Environment variables are already loaded by db.php
            $command = "python " . escapeshellarg($pythonScript) . " " . escapeshellarg($s3Key) . " " . escapeshellarg($localFilePath) . " --bucket-name " . escapeshellarg($bucket) . " 2>&1";
            
            exec($command, $output, $returnCode);
            
            $publicUrl = ($returnCode === 0) ? "https://atomicflix.sfo3.digitaloceanspaces.com/" . $s3Key : null;
            $storagePath = 'uploads/creators/' . $storedName;
            
            if ($returnCode !== 0) {
                error_log("S3 Upload failed: " . implode("\n", $output));
            }

            $stmt = $pdo->prepare("INSERT INTO creator_submission_files (submission_id, user_id, file_category, original_filename, stored_filename, storage_path, public_url, mime_type, extension, size_bytes) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)");
            $stmt->execute([
                $submissionId,
                $userId,
                $category,
                $file['name'],
                $storedName,
                $storagePath,
                $publicUrl,
                $file['type'],
                $ext,
                $file['size']
            ]);
            sendResponse([
                'status' => 'success', 
                'file_id' => $pdo->lastInsertId(), 
                'url' => $publicUrl ?? $storagePath,
                's3_status' => ($returnCode === 0 ? 'uploaded' : 'failed'),
                'error' => ($returnCode !== 0 ? implode("\n", $output) : null)
            ]);
        } else {
            sendResponse(['status' => 'error', 'message' => 'Failed to save upload'], 500);
        }

    } elseif ($id === 'message' && $requestMethod === 'POST') {
        $userId = getCurrentUserId($pdo);
        if (empty($data['message'])) sendResponse(['status' => 'error', 'message' => 'Message empty'], 400);
        $stmt = $pdo->prepare("INSERT INTO creator_messages (user_id, subject, message) VALUES (?, ?, ?)");
        $stmt->execute([$userId, $data['subject'] ?? 'Submission Message', $data['message']]);
        sendResponse(['status' => 'success', 'message' => 'Message sent']);

    } elseif ($id === 'admin-list' && $requestMethod === 'GET') {
        requireAdmin($pdo);
        $stmt = $pdo->prepare("SELECT s.*, u.username FROM creator_submissions s LEFT JOIN users u ON s.user_id = u.id ORDER BY s.created_at DESC");
        $stmt->execute();
        $submissions = $stmt->fetchAll();
        sendResponse($submissions);

    } elseif ($id === 'admin-update-status' && $requestMethod === 'POST') {
        requireAdmin($pdo);
        if (empty($data['submission_id']) || empty($data['status'])) {
            sendResponse(['status' => 'error', 'message' => 'Missing submission_id or status'], 400);
        }
        $stmt = $pdo->prepare("UPDATE creator_submissions SET status = ?, admin_notes = ? WHERE id = ?");
        $stmt->execute([$data['status'], $data['admin_notes'] ?? null, $data['submission_id']]);
        sendResponse(['status' => 'success', 'message' => 'Status updated']);

    } elseif ($id === 'admin-messages' && $requestMethod === 'GET') {
        requireAdmin($pdo);
        $stmt = $pdo->prepare("SELECT m.*, u.username FROM creator_messages m LEFT JOIN users u ON m.user_id = u.id ORDER BY m.created_at DESC");
        $stmt->execute();
        sendResponse($stmt->fetchAll());
    }
}

// --- User Resource ---
if ($resource === 'user') {
    if ($id === 'profile' && $requestMethod === 'GET') {
        $userId = getCurrentUserId($pdo);
    } else {
        $userId = requireAuth($pdo);
    }
    $data = getJsonInput();

    if ($id === 'profile') {
        if ($requestMethod === 'GET') {
            $stmt = $pdo->prepare("SELECT id, username, email, role, profile_bio, avatar_url, facebook_id, twitter_id, google_id, created_at FROM users WHERE id = ?");
            $stmt->execute([$userId]);
            $user = $stmt->fetch();
            sendResponse($user);
        } elseif ($requestMethod === 'PUT') {
            $username = $data['username'] ?? null;
            $email = $data['email'] ?? null;
            $bio = $data['profile_bio'] ?? null;
            
            $updates = [];
            $params = [];
            if ($username) { $updates[] = "username = ?"; $params[] = $username; }
            if ($email) { $updates[] = "email = ?"; $params[] = $email; }
            if ($bio !== null) { $updates[] = "profile_bio = ?"; $params[] = $bio; }
            
            if (empty($updates)) {
                sendResponse(['status' => 'error', 'message' => 'No fields to update'], 400);
            }
            
            $params[] = $userId;
            $stmt = $pdo->prepare("UPDATE users SET " . implode(", ", $updates) . " WHERE id = ?");
            $stmt->execute($params);
            sendResponse(['status' => 'success', 'message' => 'Profile updated']);
        }
    } elseif ($id === 'avatar' && $requestMethod === 'POST') {
        $avatarUrl = $data['avatar_url'] ?? '';
        if (!$avatarUrl) {
            sendResponse(['status' => 'error', 'message' => 'avatar_url is required'], 400);
        }
        $stmt = $pdo->prepare("UPDATE users SET avatar_url = ? WHERE id = ?");
        $stmt->execute([$avatarUrl, $userId]);
        
        $stmt = $pdo->prepare("INSERT INTO avatars (user_id, file_path, is_current) VALUES (?, ?, 1)");
        $stmt->execute([$userId, $avatarUrl]);
        
        sendResponse(['status' => 'success', 'message' => 'Avatar updated']);
    } elseif ($id === 'account' && $requestMethod === 'DELETE') {
        $stmt = $pdo->prepare("DELETE FROM users WHERE id = ?");
        $stmt->execute([$userId]);
        session_destroy();
        sendResponse(['status' => 'success', 'message' => 'Account deleted']);
    } elseif ($id === 'notifications') {
        $subId = $parts[2] ?? null;
        if ($subId === 'settings') {
            if ($requestMethod === 'GET') {
                $stmt = $pdo->prepare("SELECT email_notifications, account_activity_notifications, new_content_notifications FROM notification_settings WHERE user_id = ?");
                $stmt->execute([$userId]);
                $settings = $stmt->fetch();
                sendResponse($settings);
            } elseif ($requestMethod === 'PUT') {
                $email = isset($data['email_notifications']) ? (int)$data['email_notifications'] : null;
                $activity = isset($data['account_activity_notifications']) ? (int)$data['account_activity_notifications'] : null;
                $content = isset($data['new_content_notifications']) ? (int)$data['new_content_notifications'] : null;
                
                $updates = [];
                $params = [];
                if ($email !== null) { $updates[] = "email_notifications = ?"; $params[] = $email; }
                if ($activity !== null) { $updates[] = "account_activity_notifications = ?"; $params[] = $activity; }
                if ($content !== null) { $updates[] = "new_content_notifications = ?"; $params[] = $content; }
                
                if (empty($updates)) {
                    sendResponse(['status' => 'error', 'message' => 'No fields to update'], 400);
                }
                
                $params[] = $userId;
                $stmt = $pdo->prepare("UPDATE notification_settings SET " . implode(", ", $updates) . " WHERE user_id = ?");
                $stmt->execute($params);
                sendResponse(['status' => 'success', 'message' => 'Notification settings updated']);
            }
        }
    } elseif ($id === 'favorites' && $requestMethod === 'GET') {
        $userId = getCurrentUserId($pdo);
        // Series favorites
        $stmt = $pdo->prepare("SELECT s.* FROM series s JOIN favorites f ON s.id = f.series_id WHERE f.user_id = ? AND (s.hidden IS NULL OR s.hidden != 1)");
        $stmt->execute([$userId]);
        $seriesFavs = $stmt->fetchAll();
        foreach ($seriesFavs as &$s) {
            $s['tags'] = json_decode($s['tags'] ?? '[]', true);
            $s['type'] = 'series';
        }
        
        // Blitz favorites
        $stmt = $pdo->prepare("SELECT b.* FROM blitz_videos b JOIN favorites f ON b.id = f.video_id WHERE f.user_id = ?");
        $stmt->execute([$userId]);
        $blitzFavs = $stmt->fetchAll();
        foreach ($blitzFavs as &$b) {
            $b['tags'] = json_decode($b['tags'] ?? '[]', true);
            $b['type'] = 'blitz';
        }
        
        sendResponse(['series' => $seriesFavs, 'blitz' => $blitzFavs]);
    }
}

// --- Videos Resource ---
if ($resource === 'videos') {
    $data = getJsonInput();
    if ($id) {
        $subAction = $parts[2] ?? '';
        if ($subAction === 'like') {
            $userId = getCurrentUserId($pdo);
            if ($requestMethod === 'POST') {
                $stmt = $pdo->prepare("SELECT id FROM chapters WHERE id = ?");
                $stmt->execute([$id]);
                $type = $stmt->fetch() ? 'chapter' : 'blitz';
                $stmt = $pdo->prepare("INSERT IGNORE INTO likes (user_id, content_type, content_id) VALUES (?, ?, ?)");
                $stmt->execute([$userId, $type, $id]);
                sendResponse(['status' => 'success', 'message' => 'Liked']);
            } elseif ($requestMethod === 'DELETE') {
                $stmt = $pdo->prepare("DELETE FROM likes WHERE user_id = ? AND content_id = ?");
                $stmt->execute([$userId, $id]);
                sendResponse(['status' => 'success', 'message' => 'Unliked']);
            }
        } elseif ($subAction === 'comments') {
            if ($requestMethod === 'GET') {
                $userId = getCurrentUserId($pdo);
                $stmt = $pdo->prepare("SELECT c.*, u.username, u.avatar_url, (SELECT COUNT(*) FROM likes l WHERE l.content_id = c.id AND l.content_type = 'comment') as like_count, EXISTS(SELECT 1 FROM likes l WHERE l.content_id = c.id AND l.content_type = 'comment' AND l.user_id = ?) as is_liked FROM comments c JOIN users u ON c.user_id = u.id WHERE c.content_id = ? ORDER BY c.created_at DESC");
                $stmt->execute([$userId, $id]);
                sendResponse($stmt->fetchAll());
            } elseif ($requestMethod === 'POST') {
                $userId = requireAuth($pdo, 'Please log in to use this feature');
                $text = $data['comment_text'] ?? '';
                if (!$text) sendResponse(['status' => 'error', 'message' => 'Comment text required'], 400);
                $stmt = $pdo->prepare("SELECT id FROM chapters WHERE id = ?");
                $stmt->execute([$id]);
                $type = $stmt->fetch() ? 'chapter' : 'blitz';
                $stmt = $pdo->prepare("INSERT INTO comments (user_id, content_type, content_id, comment_text) VALUES (?, ?, ?, ?)");
                $stmt->execute([$userId, $type, $id, $text]);
                sendResponse(['status' => 'success', 'message' => 'Comment added', 'comment_id' => $pdo->lastInsertId()]);
            }
        } elseif ($subAction === 'favorite') {
            $userId = requireAuth($pdo, 'Please log in to use this feature');
            if ($requestMethod === 'POST') {
                $stmt = $pdo->prepare("INSERT IGNORE INTO favorites (user_id, video_id) VALUES (?, ?)");
                $stmt->execute([$userId, $id]);
                sendResponse(['status' => 'success', 'message' => 'Added to favorites']);
            } elseif ($requestMethod === 'DELETE') {
                $stmt = $pdo->prepare("DELETE FROM favorites WHERE user_id = ? AND video_id = ?");
                $stmt->execute([$userId, $id]);
                sendResponse(['status' => 'success', 'message' => 'Removed from favorites']);
            }
        }
    }
}

// --- Series Extra Actions ---
if ($resource === 'series' && $requestMethod !== 'GET') {
    $data = getJsonInput();
    if ($id) {
        $subAction = $parts[2] ?? '';
        if ($subAction === 'recommend' && $requestMethod === 'POST') {
            $userId = requireAuth($pdo);
            $email = $data['email'] ?? '';
            if (!$email) sendResponse(['status' => 'error', 'message' => 'Email required'], 400);
            sendResponse(['status' => 'success', 'message' => "Recommendation sent to $email"]);
        } elseif ($subAction === 'favorite') {
            $userId = requireAuth($pdo, 'Please log in to use this feature');
            if ($requestMethod === 'POST') {
                $stmt = $pdo->prepare("INSERT IGNORE INTO favorites (user_id, series_id) VALUES (?, ?)");
                $stmt->execute([$userId, $id]);
                sendResponse(['status' => 'success', 'message' => 'Added to favorites']);
            } elseif ($requestMethod === 'DELETE') {
                $stmt = $pdo->prepare("DELETE FROM favorites WHERE user_id = ? AND series_id = ?");
                $stmt->execute([$userId, $id]);
                sendResponse(['status' => 'success', 'message' => 'Removed from favorites']);
            }
        } elseif ($subAction === 'reviews' && $requestMethod === 'POST') {
            $userId = requireAuth($pdo, 'Please log in to use this feature');
            $rating = $data['rating'] ?? 0;
            $text = $data['review_text'] ?? '';
            if ($rating < 1 || $rating > 5) sendResponse(['status' => 'error', 'message' => 'Rating must be 1-5'], 400);
            $stmt = $pdo->prepare("INSERT INTO reviews (user_id, series_id, rating, review_text) VALUES (?, ?, ?, ?)");
            $stmt->execute([$userId, $id, $rating, $text]);
            sendResponse(['status' => 'success', 'message' => 'Review added', 'review_id' => $pdo->lastInsertId()]);
        }
    }
}

// --- Specific Rating/Reviews GET (non-auth) ---
if ($resource === 'series' && $requestMethod === 'GET' && $id) {
    $subAction = $parts[2] ?? '';
    if ($subAction === 'rating') {
        $stmt = $pdo->prepare("SELECT AVG(rating) as average, COUNT(*) as count FROM reviews WHERE series_id = ?");
        $stmt->execute([$id]);
        $rating = $stmt->fetch();
        sendResponse(['average' => round((float)($rating['average'] ?? 0), 1), 'count' => (int)$rating['count']]);
    } elseif ($subAction === 'reviews') {
        $userId = getCurrentUserId($pdo);
        $stmt = $pdo->prepare("SELECT r.*, u.username, u.avatar_url, (SELECT COUNT(*) FROM likes l WHERE l.content_id = r.id AND l.content_type = 'review') as like_count, EXISTS(SELECT 1 FROM likes l WHERE l.content_id = r.id AND l.content_type = 'review' AND l.user_id = ?) as is_liked FROM reviews r JOIN users u ON r.user_id = u.id WHERE r.series_id = ? ORDER BY r.created_at DESC");
        $stmt->execute([$userId, $id]);
        sendResponse($stmt->fetchAll());
    }
}

// --- Comments/Reviews Actions ---
if ($resource === 'comments' || $resource === 'reviews') {
    $userId = requireAuth($pdo);
    $data = getJsonInput();
    $subAction = $parts[2] ?? '';
    if ($id) {
        if ($subAction === 'like') {
            $type = ($resource === 'comments') ? 'comment' : 'review';
            if ($requestMethod === 'POST') {
                $stmt = $pdo->prepare("INSERT IGNORE INTO likes (user_id, content_type, content_id) VALUES (?, ?, ?)");
                $stmt->execute([$userId, $type, $id]);
                sendResponse(['status' => 'success', 'message' => 'Liked']);
            } elseif ($requestMethod === 'DELETE') {
                $stmt = $pdo->prepare("DELETE FROM likes WHERE user_id = ? AND content_type = ? AND content_id = ?");
                $stmt->execute([$userId, $type, $id]);
                sendResponse(['status' => 'success', 'message' => 'Unliked']);
            }
        } else {
            $table = $resource;
            $stmt = $pdo->prepare("SELECT user_id FROM $table WHERE id = ?");
            $stmt->execute([$id]);
            $item = $stmt->fetch();
            $stmtAdmin = $pdo->prepare("SELECT role FROM users WHERE id = ?");
            $stmtAdmin->execute([$userId]);
            $isAdmin = ($stmtAdmin->fetch()['role'] ?? '') === 'admin';
            if (!$item || ($item['user_id'] != $userId && !$isAdmin)) sendResponse(['status' => 'error', 'message' => 'Unauthorized'], 403);
            if ($requestMethod === 'PUT') {
                if ($table === 'comments') {
                    $stmt = $pdo->prepare("UPDATE comments SET comment_text = ? WHERE id = ?");
                    $stmt->execute([$data['comment_text'] ?? '', $id]);
                } else {
                    $stmt = $pdo->prepare("UPDATE reviews SET rating = ?, review_text = ? WHERE id = ?");
                    $stmt->execute([$data['rating'] ?? 5, $data['review_text'] ?? '', $id]);
                }
                sendResponse(['status' => 'success', 'message' => 'Updated']);
            } elseif ($requestMethod === 'DELETE') {
                $stmt = $pdo->prepare("DELETE FROM $table WHERE id = ?");
                $stmt->execute([$id]);
                sendResponse(['status' => 'success', 'message' => 'Deleted']);
            }
        }
    }
}

// --- Admin Resource ---
if ($resource === 'admin') {
    requireAdmin($pdo);
    $data = getJsonInput();
    $subAction = $parts[1] ?? '';
    $subId = $parts[2] ?? null;
    $subSubAction = $parts[3] ?? null;
    $allowedTables = ['blitz_videos', 'chapters', 'featured_items', 'series', 'users', 'comments', 'replies', 'reviews', 'social_links', 'creator_submissions', 'creator_messages'];

    if ($subAction === 'crud' && $subId && $subSubAction === 'describe' && $requestMethod === 'GET') {
        $table = $subId;
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }
        $stmt = $pdo->query("DESCRIBE `$table` ");
        sendResponse($stmt->fetchAll());
    } elseif ($subAction === 'crud' && $subId && $requestMethod === 'GET') {
        $table = $subId;
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }
        $stmt = $pdo->query("SELECT * FROM `$table` ");
        sendResponse($stmt->fetchAll());
    } elseif ($subAction === 'crud' && $subId && $requestMethod === 'POST') {
        $table = $subId;
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }
        $fields = array_keys($data);
        if (empty($fields)) {
            sendResponse(['status' => 'error', 'message' => 'No data provided'], 400);
        }
        $placeholders = array_fill(0, count($fields), '?');
        $sql = "INSERT INTO `$table` (`" . implode("`, `", $fields) . "`) VALUES (" . implode(", ", $placeholders) . ")";
        $stmt = $pdo->prepare($sql);
        $stmt->execute(array_values($data));
        sendResponse(['status' => 'success', 'message' => 'Record created', 'id' => $pdo->lastInsertId()]);
    } elseif ($subAction === 'crud' && $subId && $subSubAction && $requestMethod === 'PUT') {
        $table = $subId;
        $recordId = $subSubAction;
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }

        // Handle primary key identification for updates and deletes
        $where = "id = ?";
        $whereValues = [$recordId];
        $pkColumns = ['id'];

        if ($table === 'chapters') {
            $parts = explode('___', $recordId);
            if (count($parts) === 2) {
                $where = "series_id = ? AND id = ?";
                $whereValues = [$parts[0], $parts[1]];
                $pkColumns = ['series_id', 'id'];
            }
        }

        $fields = [];
        $values = [];
        foreach ($data as $key => $value) {
            // We can update PK columns if needed, as long as we use the original ones in WHERE
            $fields[] = "`$key` = ?";
            $values[] = $value;
        }
        if (empty($fields)) {
            sendResponse(['status' => 'error', 'message' => 'No data to update'], 400);
        }
        $values = array_merge($values, $whereValues);
        $sql = "UPDATE `$table` SET " . implode(", ", $fields) . " WHERE $where";
        $stmt = $pdo->prepare($sql);
        $stmt->execute($values);
        sendResponse(['status' => 'success', 'message' => 'Record updated']);
    } elseif ($subAction === 'crud' && $subId && $subSubAction && $requestMethod === 'DELETE') {
        $table = $subId;
        $recordId = $subSubAction;
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }

        $where = "id = ?";
        $whereValues = [$recordId];
        if ($table === 'chapters') {
            $parts = explode('___', $recordId);
            if (count($parts) === 2) {
                $where = "series_id = ? AND id = ?";
                $whereValues = [$parts[0], $parts[1]];
            }
        }

        $stmt = $pdo->prepare("DELETE FROM `$table` WHERE $where");
        $stmt->execute($whereValues);
        sendResponse(['status' => 'success', 'message' => 'Record deleted']);
    } elseif ($subAction === 'featured' && $requestMethod === 'PUT') {
        $pdo->exec("DELETE FROM featured_items");
        $stmt = $pdo->prepare("INSERT INTO featured_items (type, item_id, label, reason) VALUES (?, ?, ?, ?)");
        foreach ($data as $item) $stmt->execute([$item['type'], $item['id'], $item['label'] ?? '', $item['reason'] ?? '']);
        sendResponse(['status' => 'success', 'message' => 'Featured updated']);
    } elseif ($subAction === 'series') {
        if ($subId) {
            if ($subSubAction === 'status' && $requestMethod === 'PATCH') {
                $stmt = $pdo->prepare("UPDATE series SET status = ? WHERE id = ?");
                $stmt->execute([$data['status'] ?? '', $subId]);
                sendResponse(['status' => 'success', 'message' => 'Status updated']);
            } elseif ($subSubAction === 'assets' && $requestMethod === 'PUT') {
                $stmt = $pdo->prepare("UPDATE series SET banner = COALESCE(?, banner), poster = COALESCE(?, poster) WHERE id = ?");
                $stmt->execute([$data['banner'] ?? null, $data['poster'] ?? null, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Assets updated']);
            } elseif ($requestMethod === 'PUT') {
                $stmt = $pdo->prepare("UPDATE series SET title = COALESCE(?, title), description = COALESCE(?, description), author = COALESCE(?, author) WHERE id = ?");
                $stmt->execute([$data['title'] ?? null, $data['description'] ?? null, $data['author'] ?? null, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Series updated']);
            }
        } elseif ($requestMethod === 'POST') {
            $stmt = $pdo->prepare("INSERT INTO series (id, title, author, description) VALUES (?, ?, ?, ?)");
            $stmt->execute([$data['id'], $data['title'], $data['author'] ?? '', $data['description'] ?? '']);
            sendResponse(['status' => 'success', 'message' => 'Series created']);
        }
    } elseif ($subAction === 'chapters' && $subId === 'thumbnail' && $requestMethod === 'POST') {
        $chapterId = trim($data['id'] ?? '');
        $seriesId = trim($data['series_id'] ?? '');
        $imageData = $data['image'] ?? null;
        $timestamp = $data['timestamp'] ?? null;
        $previewOnly = !empty($data['preview_only']);

        if ($chapterId === '' || $seriesId === '') {
            sendResponse(['status' => 'error', 'message' => 'id and series_id are required'], 400);
        }

        if (!preg_match('/^[a-z0-9][a-z0-9_-]*$/i', $chapterId) || !preg_match('/^[a-z0-9][a-z0-9_-]*$/i', $seriesId)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid id or series_id'], 400);
        }

        $chapterStmt = $pdo->prepare("SELECT id, series_id, thumbnail, video FROM chapters WHERE id = ? AND series_id = ? LIMIT 1");
        $chapterStmt->execute([$chapterId, $seriesId]);
        $chapter = $chapterStmt->fetch();
        if (!$chapter) {
            sendResponse(['status' => 'error', 'message' => 'Chapter not found'], 404);
        }

        if (is_string($imageData) && trim($imageData) !== '') {
            $binaryImage = decodeBase64Image($imageData);
            if ($binaryImage === null) {
                sendResponse(['status' => 'error', 'message' => 'Invalid image payload'], 400);
            }
        } else {
            if ($timestamp === null || !is_numeric($timestamp)) {
                sendResponse(['status' => 'error', 'message' => 'image or timestamp is required'], 400);
            }

            $timestampFloat = (float) $timestamp;
            if (!is_finite($timestampFloat) || $timestampFloat < 0) {
                sendResponse(['status' => 'error', 'message' => 'Invalid timestamp'], 400);
            }

            $videoSource = trim((string) ($chapter['video'] ?? ''));
            if ($videoSource === '') {
                sendResponse(['status' => 'error', 'message' => 'Chapter has no video source'], 400);
            }

            $captureError = null;
            $binaryImage = captureSquareJpegFromVideo($videoSource, $timestampFloat, $captureError);
            if ($binaryImage === null) {
                $message = 'Unable to capture thumbnail from video source.';
                if (is_string($captureError) && $captureError !== '') {
                    $message .= ' ' . $captureError;
                }
                sendResponse(['status' => 'error', 'message' => $message], 500);
            }
        }

        if ($previewOnly) {
            sendResponse([
                'status' => 'success',
                'preview_data_url' => 'data:image/jpeg;base64,' . base64_encode($binaryImage),
                'previous_thumbnail' => $chapter['thumbnail']
            ]);
        }

        $relativePath = "assets/thumbnails/{$seriesId}/{$chapterId}.jpg";
        $basePath = realpath(__DIR__ . '/../../');
        if ($basePath === false) {
            sendResponse(['status' => 'error', 'message' => 'Unable to resolve base path'], 500);
        }

        $absolutePath = $basePath . DIRECTORY_SEPARATOR . str_replace('/', DIRECTORY_SEPARATOR, $relativePath);
        $targetDir = dirname($absolutePath);

        if (!is_dir($targetDir) && !mkdir($targetDir, 0775, true) && !is_dir($targetDir)) {
            sendResponse(['status' => 'error', 'message' => 'Unable to create thumbnail directory'], 500);
        }

        if (!saveSquareJpegThumbnail($binaryImage, $absolutePath)) {
            sendResponse(['status' => 'error', 'message' => 'Failed to process thumbnail image'], 500);
        }

        $updateStmt = $pdo->prepare("UPDATE chapters SET thumbnail = ? WHERE id = ? AND series_id = ?");
        $updateStmt->execute([$relativePath, $chapterId, $seriesId]);

        sendResponse([
            'status' => 'success',
            'thumbnail' => $relativePath,
            'previous_thumbnail' => $chapter['thumbnail']
        ]);
    } elseif ($subAction === 'episodes') {
        if ($subId) {
            if ($subSubAction === 'status' && $requestMethod === 'PATCH') {
                $stmt = $pdo->prepare("UPDATE chapters SET isPublished = ? WHERE id = ?");
                $stmt->execute([$data['isPublished'] ?? 1, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Episode status updated']);
            } elseif ($subSubAction === 'assets' && $requestMethod === 'PUT') {
                $stmt = $pdo->prepare("UPDATE chapters SET thumbnail = COALESCE(?, thumbnail), video = COALESCE(?, video) WHERE id = ?");
                $stmt->execute([$data['thumbnail'] ?? null, $data['video'] ?? null, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Episode assets updated']);
            } elseif ($requestMethod === 'PUT') {
                $stmt = $pdo->prepare("UPDATE chapters SET title = COALESCE(?, title), description = COALESCE(?, description) WHERE id = ?");
                $stmt->execute([$data['title'] ?? null, $data['description'] ?? null, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Episode updated']);
            }
        } elseif ($requestMethod === 'POST') {
            $stmt = $pdo->prepare("INSERT INTO chapters (id, series_id, number, title) VALUES (?, ?, ?, ?)");
            $stmt->execute([$data['id'], $data['series_id'], $data['number'], $data['title']]);
            sendResponse(['status' => 'success', 'message' => 'Episode created']);
        }
    } elseif ($subAction === 'blitz' && $requestMethod === 'POST') {
        $stmt = $pdo->prepare("INSERT INTO blitz_videos (id, title, creator, description) VALUES (?, ?, ?, ?)");
        $stmt->execute([$data['id'], $data['title'], $data['creator'] ?? '', $data['description'] ?? '']);
        sendResponse(['status' => 'success', 'message' => 'Blitz video created']);
    } elseif ($subAction === 'users') {
        if ($subId) {
            if ($subSubAction === 'ban') {
                $val = ($requestMethod === 'POST') ? 1 : 0;
                $stmt = $pdo->prepare("UPDATE users SET is_banned = ? WHERE id = ?");
                $stmt->execute([$val, $subId]);
                sendResponse(['status' => 'success', 'message' => 'Ban status updated']);
            } elseif ($requestMethod === 'GET') {
                $stmt = $pdo->prepare("SELECT * FROM users WHERE id = ?");
                $stmt->execute([$subId]);
                sendResponse($stmt->fetch());
            } elseif ($requestMethod === 'PUT') {
                $stmt = $pdo->prepare("UPDATE users SET role = ? WHERE id = ?");
                $stmt->execute([$data['role'] ?? 'user', $subId]);
                sendResponse(['status' => 'success', 'message' => 'User updated']);
            }
        } else {
            sendResponse($pdo->query("SELECT id, username, email, role, is_banned FROM users")->fetchAll());
        }
    } elseif ($subAction === 'sync' && $subId && $subSubAction && $requestMethod === 'POST') {
        $table = $subId;
        $recordId = $subSubAction;
        $isDevUrl = (isset($_SERVER['HTTP_HOST']) && $_SERVER['HTTP_HOST'] === 'dev.atomicflix.com');
        if (!$isDevUrl) {
            sendResponse(['status' => 'error', 'message' => 'Sync only allowed from dev environment'], 403);
        }
        if (!in_array($table, $allowedTables)) {
            sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);
        }
        $where = "id = ?";
        $whereValues = [$recordId];
        if ($table === 'chapters') {
            $parts = explode('___', $recordId);
            if (count($parts) === 2) {
                $where = "series_id = ? AND id = ?";
                $whereValues = [$parts[0], $parts[1]];
            }
        }
        $stmt = $pdo->prepare("SELECT * FROM `$table` WHERE $where");
        $stmt->execute($whereValues);
        $record = $stmt->fetch();
        if (!$record) sendResponse(['status' => 'error', 'message' => 'Record not found'], 404);
        try {
            $prodPdo = getDbConnection(false);
        } catch (\PDOException $e) {
            sendResponse(['status' => 'error', 'message' => 'Production DB error: ' . $e->getMessage()], 500);
        }
        $fields = array_keys($record);
        $placeholders = array_fill(0, count($fields), '?');
        $updates = [];
        foreach ($fields as $field) $updates[] = "`$field` = VALUES(`$field`)";
        $sql = "INSERT INTO `$table` (`" . implode("`, `", $fields) . "`) VALUES (" . implode(", ", $placeholders) . ") ON DUPLICATE KEY UPDATE " . implode(", ", $updates);
        $stmt = $prodPdo->prepare($sql);
        $stmt->execute(array_values($record));
        sendResponse(['status' => 'success', 'message' => 'Record synced to production']);
    } elseif ($subAction === 'analytics' && $requestMethod === 'GET') {
        sendResponse([
            'total_users' => $pdo->query("SELECT COUNT(*) FROM users")->fetchColumn(),
            'total_likes' => $pdo->query("SELECT COUNT(*) FROM likes")->fetchColumn(),
            'total_comments' => $pdo->query("SELECT COUNT(*) FROM comments")->fetchColumn()
        ]);
    } elseif ($subAction === 'settings' && $requestMethod === 'GET') {
        $site = $pdo->query("SELECT * FROM site_settings WHERE id = 1")->fetch();
        $hero = $pdo->query("SELECT * FROM hero_section WHERE id = 1")->fetch();
        $suggest = $pdo->query("SELECT * FROM suggest_book WHERE id = 1")->fetch();
        sendResponse([
            'site_settings' => $site,
            'hero_section' => $hero,
            'suggest_book' => $suggest
        ]);
    } elseif ($subAction === 'settings' && $subId && $requestMethod === 'POST') {
        $table = $subId;
        $allowed = ['site_settings', 'hero_section', 'suggest_book'];
        if (!in_array($table, $allowed)) sendResponse(['status' => 'error', 'message' => 'Invalid table'], 400);

        $fields = array_keys($data);
        if (empty($fields)) sendResponse(['status' => 'error', 'message' => 'No data'], 400);

        $sets = [];
        $values = [];
        foreach ($fields as $f) {
            if ($f === 'id') continue;
            $sets[] = "`$f` = ?";
            $values[] = $data[$f];
        }
        $sql = "UPDATE `$table` SET " . implode(", ", $sets) . " WHERE id = 1";
        $stmt = $pdo->prepare($sql);
        $stmt->execute($values);
        sendResponse(['status' => 'success', 'message' => 'Settings updated']);
    } elseif ($subAction === 'env-dump' && $requestMethod === 'GET') {
        $redact = function($arr) {
            $result = [];
            foreach ($arr as $k => $v) {
                if (strpos(strtoupper($k), '_PASS') !== false) {
                    $result[$k] = '********';
                } else {
                    $result[$k] = $v;
                }
            }
            return $result;
        };

        $envFile = [];
        $envFilePath = __DIR__ . '/../../.env';
        if (file_exists($envFilePath)) {
            $lines = file($envFilePath, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
            foreach ($lines as $line) {
                if (strpos(trim($line), '#') === 0) continue;
                $parts = explode('=', $line, 2);
                if (count($parts) === 2) {
                    $k = trim($parts[0]);
                    $v = trim($parts[1]);
                    if (strpos(strtoupper($k), '_PASS') !== false) {
                        $envFile[$k] = '********';
                    } else {
                        $envFile[$k] = $v;
                    }
                }
            }
        }

        $dump = [
            'HTTP Headers' => getallheaders(),
            'Server Config' => $_SERVER,
            'System Env' => $redact(getenv()),
            'Script Info' => [
                'PHP Version' => PHP_VERSION,
                'Interface' => PHP_SAPI,
                'File' => __FILE__,
            ],
            'Client Info' => [
                'IP' => $_SERVER['REMOTE_ADDR'] ?? 'unknown',
                'User Agent' => $_SERVER['HTTP_USER_AGENT'] ?? 'unknown',
            ],
            'Environment Variables ($_ENV)' => $redact($_ENV),
            'Session' => $redact($_SESSION),
            'Cookie' => $redact($_COOKIE),
            '.env File' => $envFile
        ];

        sendResponse($dump);
    } elseif ($subAction === 'site-info' && $requestMethod === 'PUT') {
        $stmt = $pdo->prepare("UPDATE site_settings SET title = COALESCE(?, title), tagline = COALESCE(?, tagline) WHERE id = 1");
        $stmt->execute([$data['title'] ?? null, $data['tagline'] ?? null]);
        sendResponse(['status' => 'success', 'message' => 'Site info updated']);
    } elseif ($subAction === 'contributors' && $requestMethod === 'PUT') {
        $stmt = $pdo->prepare("UPDATE contributors SET title = COALESCE(?, title), intro = COALESCE(?, intro) WHERE id = 1");
        $stmt->execute([$data['title'] ?? null, $data['intro'] ?? null]);
        sendResponse(['status' => 'success', 'message' => 'Contributors updated']);
    } elseif ($subAction === 'contact' && $requestMethod === 'PUT') {
        $stmt = $pdo->prepare("UPDATE contributors SET email = COALESCE(?, email), socialDm = COALESCE(?, socialDm) WHERE id = 1");
        $stmt->execute([$data['email'] ?? null, $data['socialDm'] ?? null]);
        sendResponse(['status' => 'success', 'message' => 'Contact info updated']);
    } elseif ($subAction === 'comments' && $subId && $requestMethod === 'DELETE') {
        $stmt = $pdo->prepare("DELETE FROM comments WHERE id = ?");
        $stmt->execute([$subId]);
        sendResponse(['status' => 'success', 'message' => 'Comment removed by admin']);
    } elseif ($subAction === 'reviews' && $subId && $requestMethod === 'DELETE') {
        $stmt = $pdo->prepare("DELETE FROM reviews WHERE id = ?");
        $stmt->execute([$subId]);
        sendResponse(['status' => 'success', 'message' => 'Review removed by admin']);
    }
}

$response = null;

// --- Outreach Resource ---
if ($resource === 'outreach') {
    requireAdmin($pdo);
    require_once __DIR__ . '/../../vendor/autoload.php';
    require_once __DIR__ . '/outreach-helpers.php';
    
    $data = getJsonInput();
    $gmail = new OutreachGmailHelper($pdo);

    if ($id === 'templates') {
        if ($requestMethod === 'GET') {
            $stmt = $pdo->query("SELECT * FROM creator_outreach_templates WHERE is_active = 1 ORDER BY name ASC");
            sendResponse($stmt->fetchAll());
        } elseif ($requestMethod === 'POST') {
            $stmt = $pdo->prepare("INSERT INTO creator_outreach_templates (name, category, description, subject_template, body_template, placeholders_json, created_at) VALUES (?, ?, ?, ?, ?, ?, NOW())");
            $stmt->execute([
                $data['name'],
                $data['category'] ?? null,
                $data['description'] ?? null,
                $data['subject_template'],
                $data['body_template'],
                isset($data['placeholders_json']) ? json_encode($data['placeholders_json']) : null
            ]);
            sendResponse(['status' => 'success', 'id' => $pdo->lastInsertId()]);
        }
    } elseif ($id === 'template' && isset($parts[2])) {
        $templateId = $parts[2];
        if ($requestMethod === 'GET') {
            $stmt = $pdo->prepare("SELECT * FROM creator_outreach_templates WHERE id = ?");
            $stmt->execute([$templateId]);
            $template = $stmt->fetch();
            if ($template) {
                $template['placeholders_json'] = json_decode($template['placeholders_json'] ?? '[]', true);
                sendResponse($template);
            } else {
                sendResponse(['status' => 'error', 'message' => 'Template not found'], 404);
            }
        } elseif ($requestMethod === 'PUT') {
            $stmt = $pdo->prepare("UPDATE creator_outreach_templates SET name = ?, category = ?, description = ?, subject_template = ?, body_template = ?, placeholders_json = ?, updated_at = NOW() WHERE id = ?");
            $stmt->execute([
                $data['name'],
                $data['category'] ?? null,
                $data['description'] ?? null,
                $data['subject_template'],
                $data['body_template'],
                isset($data['placeholders_json']) ? json_encode($data['placeholders_json']) : null,
                $templateId
            ]);
            sendResponse(['status' => 'success']);
        } elseif ($requestMethod === 'DELETE') {
            $stmt = $pdo->prepare("UPDATE creator_outreach_templates SET is_active = 0 WHERE id = ?");
            $stmt->execute([$templateId]);
            sendResponse(['status' => 'success']);
        }
    } elseif ($id === 'compose') {
        $subAction = $parts[2] ?? '';
        if ($subAction === 'preview' && $requestMethod === 'POST') {
            $result = OutreachTemplateHelper::merge($data['subject_template'], $data['body_template'], $data['placeholders'] ?? []);
            sendResponse($result);
        } elseif ($subAction === 'draft' && $requestMethod === 'POST') {
            if (!$gmail->isConnected()) sendResponse(['status' => 'error', 'message' => 'Gmail not connected'], 400);
            
            $results = [];
            $recipients = is_array($data['recipients'] ?? []) ? $data['recipients'] : [$data['recipients'] ?? ''];
            foreach ($recipients as $to) {
                $to = trim($to);
                if (empty($to)) continue;
                try {
                    $draft = $gmail->createDraft($to, $data['subject'], $data['body']);
                    $results[] = ['email' => $to, 'status' => 'success', 'draft_id' => $draft->id];
                    
                    $stmt = $pdo->prepare("INSERT INTO creator_outreach_logs (template_id, action, recipient_email, subject_sent, body_sent, gmail_draft_id, status, created_at) VALUES (?, 'draft', ?, ?, ?, ?, 'success', NOW())");
                    $stmt->execute([$data['template_id'] ?? null, $to, $data['subject'], $data['body'], $draft->id]);
                } catch (Exception $e) {
                    $results[] = ['email' => $to, 'status' => 'error', 'message' => $e->getMessage()];
                }
            }
            sendResponse(['status' => 'completed', 'results' => $results]);
        } elseif ($subAction === 'send' && $requestMethod === 'POST') {
            if (!$gmail->isConnected()) sendResponse(['status' => 'error', 'message' => 'Gmail not connected'], 400);

            $results = [];
            $recipients = is_array($data['recipients'] ?? []) ? $data['recipients'] : [$data['recipients'] ?? ''];
            foreach ($recipients as $to) {
                $to = trim($to);
                if (empty($to)) continue;
                try {
                    $message = $gmail->sendEmail($to, $data['subject'], $data['body']);
                    $results[] = ['email' => $to, 'status' => 'success', 'message_id' => $message->id];

                    $stmt = $pdo->prepare("INSERT INTO creator_outreach_logs (template_id, action, recipient_email, subject_sent, body_sent, gmail_message_id, status, created_at) VALUES (?, 'send', ?, ?, ?, ?, 'success', NOW())");
                    $stmt->execute([$data['template_id'] ?? null, $to, $data['subject'], $data['body'], $message->id]);
                } catch (Exception $e) {
                    $results[] = ['email' => $to, 'status' => 'error', 'message' => $e->getMessage()];
                    $stmt = $pdo->prepare("INSERT INTO creator_outreach_logs (template_id, action, recipient_email, subject_sent, body_sent, status, error_message, created_at) VALUES (?, 'send', ?, ?, ?, 'error', ?, NOW())");
                    $stmt->execute([$data['template_id'] ?? null, $to, $data['subject'], $data['body'], $e->getMessage()]);
                }
            }
            sendResponse(['status' => 'completed', 'results' => $results]);
        }
    } elseif ($id === 'logs' && $requestMethod === 'GET') {
        $stmt = $pdo->query("SELECT l.*, t.name as template_name FROM creator_outreach_logs l LEFT JOIN creator_outreach_templates t ON l.template_id = t.id ORDER BY l.created_at DESC LIMIT 100");
        sendResponse($stmt->fetchAll());
    } elseif ($id === 'settings') {
        if ($requestMethod === 'GET') {
            sendResponse([
                'connected' => $gmail->isConnected(),
                'email' => $gmail->getConnectedEmail(),
                'defaults' => [
                    'sender_name' => $_ENV['OUTREACH_SENDER_NAME'] ?? '',
                    'atomicflix_link' => $_ENV['OUTREACH_ATOMICFLIX_LINK'] ?? ''
                ]
            ]);
        } elseif ($requestMethod === 'DELETE') {
            $pdo->exec("DELETE FROM creator_outreach_gmail_tokens");
            sendResponse(['status' => 'success']);
        }
    }
    exit;
}

if ($requestMethod === 'GET') {
    switch ($resource) {
        case 'site':
            $stmt = $pdo->query("SELECT * FROM site_settings LIMIT 1");
            $response = $stmt->fetch();
            break;

        case 'hero':
            $stmt = $pdo->query("SELECT * FROM hero_section LIMIT 1");
            $response = $stmt->fetch();
            break;

        case 'featured':
            $stmt = $pdo->query("SELECT f.type, f.item_id as id, f.label, f.reason FROM featured_items f LEFT JOIN series s ON f.type = 'series' AND f.item_id = s.id WHERE f.type != 'series' OR (s.hidden IS NULL OR s.hidden != 1)");
            $response = $stmt->fetchAll();
            break;

        case 'series':
            $userId = getCurrentUserId($pdo);
            if ($id) {
                $stmt = $pdo->prepare("SELECT * FROM series WHERE id = ? AND (hidden IS NULL OR hidden != 1)");
                $stmt->execute([$id]);
                $series = $stmt->fetch();
                if ($series) {
                    $series['tags'] = json_decode($series['tags'] ?? '[]', true);
                    $stmt = $pdo->prepare("SELECT c.*, (SELECT COUNT(*) FROM likes l WHERE l.content_id = c.id AND l.content_type = 'chapter') as like_count, EXISTS(SELECT 1 FROM likes l WHERE l.content_id = c.id AND l.content_type = 'chapter' AND l.user_id = ?) as is_liked FROM chapters c WHERE c.series_id = ? AND c.isPublished = 1 ORDER BY c.number ASC");
                    $stmt->execute([$userId, $id]);
                    $series['chapters'] = $stmt->fetchAll();
                    
                    // Check if favorited
                    $stmt = $pdo->prepare("SELECT id FROM favorites WHERE user_id = ? AND series_id = ?");
                    $stmt->execute([$userId, $id]);
                    $series['is_favorited'] = (bool)$stmt->fetch();
                    
                    $response = $series;
                } else {
                    http_response_code(404);
                    $response = ['status' => 'error', 'message' => 'Series not found'];
                }
            } else {
                $stmt = $pdo->query("SELECT * FROM series WHERE (hidden IS NULL OR hidden != 1) ORDER BY sortOrder ASC");
                $allSeries = $stmt->fetchAll();
                foreach ($allSeries as &$s) {
                    $s['tags'] = json_decode($s['tags'] ?? '[]', true);
                }
                $response = $allSeries;
            }
            break;

        case 'blitz':
            $userId = getCurrentUserId($pdo);
            if ($id) {
                $stmt = $pdo->prepare("SELECT b.*, (SELECT COUNT(*) FROM likes l WHERE l.content_id = b.id AND l.content_type = 'blitz') as like_count, EXISTS(SELECT 1 FROM likes l WHERE l.content_id = b.id AND l.content_type = 'blitz' AND l.user_id = ?) as is_liked FROM blitz_videos b WHERE b.id = ?");
                $stmt->execute([$userId, $id]);
                $blitz = $stmt->fetch();
                if ($blitz) {
                    $blitz['tags'] = json_decode($blitz['tags'] ?? '[]', true);
                    // Check if favorited
                    $stmt = $pdo->prepare("SELECT id FROM favorites WHERE user_id = ? AND video_id = ?");
                    $stmt->execute([$userId, $id]);
                    $blitz['is_favorited'] = (bool)$stmt->fetch();
                    $response = $blitz;
                } else {
                    http_response_code(404);
                    $response = ['status' => 'error', 'message' => 'Blitz video not found'];
                }
            } else {
                $stmt = $pdo->query("SELECT * FROM blitz_videos ORDER BY sortOrder ASC");
                $response = $stmt->fetchAll();
            }
            break;

        case 'social':
            $stmt = $pdo->query("SELECT * FROM social_links");
            $response = $stmt->fetchAll();
            break;

        case 'contributors':
            $stmt = $pdo->query("SELECT * FROM contributors LIMIT 1");
            $contributor = $stmt->fetch();
            if ($contributor) {
                $contributorId = $contributor['id'];
                
                $stmt = $pdo->prepare("SELECT area_text FROM contributor_areas WHERE contributor_id = ?");
                $stmt->execute([$contributorId]);
                $contributor['areas'] = $stmt->fetchAll(PDO::FETCH_COLUMN);

                $stmt = $pdo->prepare("SELECT tech_text FROM contributor_techstack WHERE contributor_id = ?");
                $stmt->execute([$contributorId]);
                $contributor['techstack'] = $stmt->fetchAll(PDO::FETCH_COLUMN);

                $stmt = $pdo->prepare("SELECT step_text FROM contributor_workflow WHERE contributor_id = ?");
                $stmt->execute([$contributorId]);
                $contributor['workflow'] = $stmt->fetchAll(PDO::FETCH_COLUMN);

                $contributor['contact'] = [
                    'email' => $contributor['email'],
                    'socialDm' => $contributor['socialDm'],
                    'message' => $contributor['message']
                ];
                unset($contributor['email'], $contributor['socialDm'], $contributor['message']);
                $response = $contributor;
            }
            break;

        case 'suggest-book':
            $stmt = $pdo->query("SELECT * FROM suggest_book LIMIT 1");
            $suggest = $stmt->fetch();
            if ($suggest) {
                $suggestId = $suggest['id'];
                $stmt = $pdo->prepare("SELECT guideline_text FROM suggest_book_guidelines WHERE suggest_book_id = ?");
                $stmt->execute([$suggestId]);
                $suggest['guidelines'] = $stmt->fetchAll(PDO::FETCH_COLUMN);

                $suggest['contact'] = [
                    'email' => $suggest['email'],
                    'socialDm' => $suggest['socialDm'],
                    'message' => $suggest['message']
                ];
                unset($suggest['email'], $suggest['socialDm'], $suggest['message']);
                $response = $suggest;
            }
            break;

        case 'library':
            // Comprehensive endpoint to replace library.json
            $data = [];
            
            $stmt = $pdo->query("SELECT * FROM site_settings LIMIT 1");
            $data['site'] = $stmt->fetch();
            
            $stmt = $pdo->query("SELECT * FROM hero_section LIMIT 1");
            $data['hero'] = $stmt->fetch();
            
            $stmt = $pdo->query("SELECT f.type, f.item_id as id, f.label, f.reason FROM featured_items f LEFT JOIN series s ON f.type = 'series' AND f.item_id = s.id WHERE f.type != 'series' OR (s.hidden IS NULL OR s.hidden != 1)");
            $data['featured'] = $stmt->fetchAll();
            
            $stmt = $pdo->query("SELECT * FROM series WHERE (hidden IS NULL OR hidden != 1) ORDER BY sortOrder ASC");
            $data['series'] = $stmt->fetchAll();
            foreach ($data['series'] as &$s) {
                $s['tags'] = json_decode($s['tags'] ?? '[]', true);
                $order = (isset($s['type']) && strtolower($s['type']) === 'podcasts') ? 'DESC' : 'ASC';
                $stmtC = $pdo->prepare("SELECT * FROM chapters WHERE series_id = ? AND isPublished = 1 ORDER BY number $order");
                $stmtC->execute([$s['id']]);
                $s['chapters'] = $stmtC->fetchAll();
            }
            
            $stmt = $pdo->query("SELECT * FROM blitz_videos ORDER BY sortOrder ASC");
            $data['blitz'] = $stmt->fetchAll();
            
            $stmt = $pdo->query("SELECT * FROM social_links");
            $data['social'] = $stmt->fetchAll();
            
            // Re-using logic for contributors and suggest-book
            // (Keeping it inline for library endpoint)
            $stmt = $pdo->query("SELECT * FROM contributors LIMIT 1");
            $c = $stmt->fetch();
            if ($c) {
                $cid = $c['id'];
                $stmt2 = $pdo->prepare("SELECT area_text FROM contributor_areas WHERE contributor_id = ?");
                $stmt2->execute([$cid]);
                $c['areas'] = $stmt2->fetchAll(PDO::FETCH_COLUMN);
                $stmt2 = $pdo->prepare("SELECT tech_text FROM contributor_techstack WHERE contributor_id = ?");
                $stmt2->execute([$cid]);
                $c['techstack'] = $stmt2->fetchAll(PDO::FETCH_COLUMN);
                $stmt2 = $pdo->prepare("SELECT step_text FROM contributor_workflow WHERE contributor_id = ?");
                $stmt2->execute([$cid]);
                $c['workflow'] = $stmt2->fetchAll(PDO::FETCH_COLUMN);
                $c['contact'] = ['email' => $c['email'], 'socialDm' => $c['socialDm'], 'message' => $c['message']];
                unset($c['email'], $c['socialDm'], $c['message']);
                $data['contributors'] = $c;
            }

            $stmt = $pdo->query("SELECT * FROM suggest_book LIMIT 1");
            $sb = $stmt->fetch();
            if ($sb) {
                $sbid = $sb['id'];
                $stmt2 = $pdo->prepare("SELECT guideline_text FROM suggest_book_guidelines WHERE suggest_book_id = ?");
                $stmt2->execute([$sbid]);
                $sb['guidelines'] = $stmt2->fetchAll(PDO::FETCH_COLUMN);
                $sb['contact'] = ['email' => $sb['email'], 'socialDm' => $sb['socialDm'], 'message' => $sb['message']];
                unset($sb['email'], $sb['socialDm'], $sb['message']);
                $data['suggestBook'] = $sb;
            }
            
            $response = $data;
            break;

        default:
            http_response_code(404);
            $response = ['status' => 'error', 'message' => 'Resource not found: ' . $resource];
            break;
    }
} else {
    // For now, other methods return the mock success from before
    $input = file_get_contents('php://input');
    $postData = json_decode($input, true);
    
    $response = [
        'status' => 'success',
        'message' => "AtomicFlix API: Handled $requestMethod request to $apiPath",
        'data' => [
            'method' => $requestMethod,
            'path' => $apiPath,
            'received' => $postData ?: $_REQUEST,
            'timestamp' => date('Y-m-d H:i:s')
        ]
    ];
}

echo json_encode($response, JSON_PRETTY_PRINT);
