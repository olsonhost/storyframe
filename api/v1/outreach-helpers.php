<?php
/**
 * Helpers for Creator Outreach Gmail Integration
 */

class OutreachGmailHelper {
    private $client;
    private $service;
    private $pdo;

    public function __construct($pdo) {
        $this->pdo = $pdo;
        $this->client = $this->getAuthenticatedClient();
        if ($this->client) {
            $this->service = new Google\Service\Gmail($this->client);
        }
    }

    public function isConnected() {
        return $this->client !== null;
    }

    public function getConnectedEmail() {
        if (!$this->isConnected()) return null;
        $stmt = $this->pdo->query("SELECT google_email FROM creator_outreach_gmail_tokens LIMIT 1");
        return $stmt->fetchColumn();
    }

    private function getAuthenticatedClient() {
        $stmt = $this->pdo->query("SELECT * FROM creator_outreach_gmail_tokens LIMIT 1");
        $tokenRow = $stmt->fetch();
        if (!$tokenRow) return null;

        $encryptionKey = $_ENV['TOKEN_ENCRYPTION_KEY'] ?? 'default_key_change_me';
        $tokenJson = $this->decrypt($tokenRow['encrypted_token'], $encryptionKey);
        if (!$tokenJson) return null;
        
        $token = json_decode($tokenJson, true);

        $client = new Google\Client();
        $client->setClientId($_ENV['GOOGLE_CLIENT_ID'] ?? '');
        $client->setClientSecret($_ENV['GOOGLE_CLIENT_SECRET'] ?? '');
        $client->setAccessToken($token);

        if ($client->isAccessTokenExpired()) {
            if ($client->getRefreshToken()) {
                try {
                    $newToken = $client->fetchAccessTokenWithRefreshToken($client->getRefreshToken());
                    if (isset($newToken['error'])) return null;
                    
                    // Merge refresh token if missing in new token
                    if (!isset($newToken['refresh_token'])) {
                        $newToken['refresh_token'] = $client->getRefreshToken();
                    }

                    $encryptedToken = $this->encrypt(json_encode($newToken), $encryptionKey);
                    $expiresIn = $newToken['expires_in'] ?? 3600;
                    $expiresAt = date('Y-m-d H:i:s', time() + $expiresIn);
                    
                    $updateStmt = $this->pdo->prepare("UPDATE creator_outreach_gmail_tokens SET encrypted_token = ?, token_expires_at = ?, updated_at = NOW() WHERE id = ?");
                    $updateStmt->execute([$encryptedToken, $expiresAt, $tokenRow['id']]);
                } catch (Exception $e) {
                    return null;
                }
            } else {
                return null;
            }
        }
        return $client;
    }

    private function encrypt($data, $key) {
        $ivLength = openssl_cipher_iv_length('aes-256-cbc');
        $iv = openssl_random_pseudo_bytes($ivLength);
        $encrypted = openssl_encrypt($data, 'aes-256-cbc', $key, 0, $iv);
        return base64_encode($iv . $encrypted);
    }

    private function decrypt($data, $key) {
        $data = base64_decode($data);
        $ivSize = openssl_cipher_iv_length('aes-256-cbc');
        $iv = substr($data, 0, $ivSize);
        $encrypted = substr($data, $ivSize);
        return openssl_decrypt($encrypted, 'aes-256-cbc', $key, 0, $iv);
    }

    public function createMessage($to, $subject, $body) {
        $message = new Google\Service\Gmail\Message();
        
        // Use proper MIME encoding for subject
        $encodedSubject = "=?utf-8?B?" . base64_encode($subject) . "?=";
        
        $rawMessage = "To: $to\r\n";
        $rawMessage .= "Subject: $encodedSubject\r\n";
        $rawMessage .= "MIME-Version: 1.0\r\n";
        $rawMessage .= "Content-Type: text/plain; charset=utf-8\r\n";
        $rawMessage .= "Content-Transfer-Encoding: base64\r\n\r\n";
        $rawMessage .= base64_encode($body);
        
        $message->setRaw(strtr(base64_encode($rawMessage), array('+' => '-', '/' => '_', '=' => '')));
        return $message;
    }

    public function sendEmail($to, $subject, $body) {
        if (!$this->service) throw new Exception("Gmail service not initialized");
        $message = $this->createMessage($to, $subject, $body);
        return $this->service->users_messages->send('me', $message);
    }

    public function createDraft($to, $subject, $body) {
        if (!$this->service) throw new Exception("Gmail service not initialized");
        $message = $this->createMessage($to, $subject, $body);
        $draft = new Google\Service\Gmail\Draft();
        $draft->setMessage($message);
        return $this->service->users_drafts->create('me', $draft);
    }
}

/**
 * Outreach Template Helper
 */
class OutreachTemplateHelper {
    public static function merge($subjectTemplate, $bodyTemplate, $placeholders) {
        $subject = $subjectTemplate;
        $body = $bodyTemplate;

        foreach ($placeholders as $key => $value) {
            $search = '{{' . $key . '}}';
            $subject = str_replace($search, $value, $subject);
            $body = str_replace($search, $value, $body);
        }

        return [
            'subject' => $subject,
            'body' => $body
        ];
    }

    public static function detectPlaceholders($text) {
        preg_match_all('/\{\{(.+?)\}\}/', $text, $matches);
        return array_unique($matches[1] ?? []);
    }
}
