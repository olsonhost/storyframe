<?php
/**
 * AtomicFlix Dynamic Meta Tags
 * Generates SEO, Open Graph, Twitter meta tags, and JSON-LD Structured Data.
 */

function getMetaTags() {
    global $pdo;
    
    // 1. Define Default Values (Hardcoded fallbacks)
    $title = "AtomicFlix | Retro Sci-Fi Streaming";
    $description = "Classics, Recaps and Original Storyboards";
    $image = "assets/banners/city-at-worlds-end/cover.jpg";
    $type = "website";
    $keywords = ["sci-fi", "classic books","storyboards", "original content", "atomic zone", "serialized recaps", "retro futures", "Lorelei", "Gamora", "AtomicFlix", "Blackrush", "pirates", "sleep", "bicameral", "futility", "new media"];
    $schema = null;

    // 2. Identify Context from URL parameters
    $seriesId = $_GET['id'] ?? $_GET['series'] ?? null;
    $chapterNum = $_GET['chapter'] ?? null;
    $blitzId = $_GET['blitz'] ?? null;

    $found = false;

    // 3. Try to Fetch from Database (Primary Source)
    if (isset($pdo)) {
        try {
            // Get Site Defaults from DB if available
            $stmt = $pdo->query("SELECT title, tagline FROM site_settings LIMIT 1");
            $site = $stmt->fetch();
            if ($site) {
                $title = $site['title'] ?? $title;
                $description = $site['tagline'] ?? $description;
            }
            
            $stmt = $pdo->query("SELECT backgroundImage FROM hero_section LIMIT 1");
            $hero = $stmt->fetch();
            if ($hero) {
                $image = $hero['backgroundImage'] ?? $image;
            }

            // Handle Blitz Content
            if ($blitzId) {
                $stmt = $pdo->prepare("SELECT * FROM blitz_videos WHERE id = ?");
                $stmt->execute([$blitzId]);
                $blitz = $stmt->fetch();
                if ($blitz) {
                    $title = ($blitz['title'] ?? 'Blitz') . " | AtomicFlix";
                    $description = $blitz['description'] ?? $description;
                    $image = $blitz['thumbnail'] ?? $blitz['banner'] ?? $blitz['poster'] ?? $image;
                    $type = "video.other";
                    $found = true;
                }
            } 
            // Handle Series and Chapters
            else if ($seriesId) {
                $stmt = $pdo->prepare("SELECT * FROM series WHERE id = ? AND (hidden IS NULL OR hidden != 1)");
                $stmt->execute([$seriesId]);
                $series = $stmt->fetch();
                
                if ($series) {
                    $seriesTags = json_decode($series['tags'] ?? '[]', true);
                    if ($chapterNum) {
                        $stmt = $pdo->prepare("SELECT * FROM chapters WHERE series_id = ? AND number = ?");
                        $stmt->execute([$series['id'], $chapterNum]);
                        $chapter = $stmt->fetch();
                        if ($chapter) {
                            $title = ($series['title'] ?? 'Series') . " - Ch " . $chapter['number'] . ": " . ($chapter['title'] ?? 'Untitled') . " | AtomicFlix";
                            $description = $chapter['description'] ?? ($series['description'] ?? $description);
                            $image = $chapter['thumbnail'] ?? $series['banner'] ?? $series['poster'] ?? $image;
                            $type = "video.episode";
                            $keywords = array_merge($keywords, [$series['title'], $series['author'] ?? '', $series['genre'] ?? ''], $seriesTags);
                            
                            $schema = [
                                "@context" => "https://schema.org",
                                "@type" => "TVEpisode",
                                "name" => $chapter['title'] ?? "Chapter " . $chapter['number'],
                                "description" => $description,
                                "episodeNumber" => $chapter['number'],
                                "partOfSeries" => [
                                    "@type" => "TVSeries",
                                    "name" => $series['title'],
                                    "author" => ["@type" => "Person", "name" => $series['author'] ?? 'Classic Sci-Fi'],
                                    "genre" => $series['genre'] ?? 'Sci-Fi'
                                ]
                            ];
                            $found = true;
                        }
                    }
                    
                    if (!$found) {
                        $title = ($series['title'] ?? 'Series') . " | " . ($series['author'] ?? 'Classic Sci-Fi') . " Recap";
                        $description = $series['description'] ?? $description;
                        $image = $series['banner'] ?? $series['poster'] ?? $image;
                        $type = "video.tv_show";
                        $keywords = array_merge($keywords, [$series['title'], $series['author'] ?? '', $series['genre'] ?? ''], $seriesTags);
                        
                        $schema = [
                            "@context" => "https://schema.org",
                            "@type" => "TVSeries",
                            "name" => $series['title'],
                            "description" => $description,
                            "author" => ["@type" => "Person", "name" => $series['author'] ?? 'Classic Sci-Fi'],
                            "genre" => $series['genre'] ?? 'Sci-Fi'
                        ];
                        $found = true;
                    }
                }
            }
        } catch (Exception $e) {
            // DB error, will fallback to library.json logic below
        }
    }

    // 4. Fallback to library.json (Secondary Source / Legacy)
    if (!$found) {
        $libraryFile = __DIR__ . '/../../data/library.json';
        if (file_exists($libraryFile)) {
            $library = json_decode(file_get_contents($libraryFile), true);
            if ($library) {
                // If not already set by DB site settings
                if (!isset($pdo)) {
                    $title = $library['site']['title'] ?? $title;
                    $description = $library['site']['tagline'] ?? $description;
                    $image = $library['hero']['backgroundImage'] ?? $image;
                }

                if ($blitzId) {
                    foreach ($library['blitz'] ?? [] as $blitz) {
                        if ($blitz['id'] === $blitzId) {
                            $title = ($blitz['title'] ?? 'Blitz') . " | AtomicFlix";
                            $description = $blitz['description'] ?? $description;
                            $image = $blitz['thumbnail'] ?? $image;
                            $type = "video.other";
                            $found = true;
                            break;
                        }
                    }
                } else if ($seriesId) {
                    foreach ($library['series'] ?? [] as $series) {
                        if ($series['id'] === $seriesId) {
                            if ($chapterNum) {
                                foreach ($series['chapters'] ?? [] as $chapter) {
                                    if ($chapter['number'] == $chapterNum) {
                                        $title = ($series['title'] ?? 'Series') . " - Ch " . $chapter['number'] . ": " . ($chapter['title'] ?? 'Untitled') . " | AtomicFlix";
                                        $description = $chapter['description'] ?? ($series['description'] ?? $description);
                                        $image = $chapter['thumbnail'] ?? ($series['banner'] ?? $series['poster'] ?? $image);
                                        $type = "video.episode";
                                        $found = true;
                                        break 2;
                                    }
                                }
                            } else {
                                $title = ($series['title'] ?? 'Series') . " | " . ($series['author'] ?? 'Classic Sci-Fi') . " Recap";
                                $description = $series['description'] ?? $description;
                                $image = $series['banner'] ?? $series['poster'] ?? $image;
                                $type = "video.tv_show";
                                $found = true;
                            }
                            break;
                        }
                    }
                }
            }
        }
    }

    // Default Home Page Schema
    if (!$found) {
        $schema = [
            "@context" => "https://schema.org",
            "@type" => "WebSite",
            "name" => "AtomicFlix",
            "url" => "https://atomicflix.com",
            "description" => $description
        ];
    }

    return generateMetaHtml($title, $description, $image, $type, $keywords, $schema);
}

function generateMetaHtml($title, $description, $image, $type, $keywords, $schema) {
    // Detect protocol and host
    $protocol = (isset($_SERVER['HTTPS']) && $_SERVER['HTTPS'] === 'on') || 
                (isset($_SERVER['HTTP_X_FORWARDED_PROTO']) && $_SERVER['HTTP_X_FORWARDED_PROTO'] === 'https') ? "https" : "http";
    $host = $_SERVER['HTTP_HOST'] ?? 'atomicflix.com';
    $uri = $_SERVER['REQUEST_URI'] ?? '/';
    $fullUrl = "$protocol://$host$uri";
    
    // Ensure image is absolute
    $absoluteImage = $image;
    if ($image && strpos($image, 'http') !== 0) {
        $imagePath = ltrim($image, '/');
        $absoluteImage = "$protocol://$host/$imagePath";
    }

    $title_attr = htmlspecialchars($title);
    $desc_attr = htmlspecialchars($description);
    $keywords_attr = htmlspecialchars(implode(', ', array_unique(array_filter($keywords))));
    $url_attr = htmlspecialchars($fullUrl);
    $img_attr = htmlspecialchars($absoluteImage);

    $html = "\n    <title>$title_attr</title>\n";
    $html .= "    <meta name=\"description\" content=\"$desc_attr\">\n";
    $html .= "    <meta name=\"keywords\" content=\"$keywords_attr\">\n";
    $html .= "    <link rel=\"icon\" type=\"image/png\" href=\"favicon.png\">\n";

    $html .= "\n    <!-- Social & Structured Data -->\n";
    $html .= "    <meta property=\"og:type\" content=\"$type\">\n";
    $html .= "    <meta property=\"og:url\" id=\"og-url\" content=\"$url_attr\">\n";
    $html .= "    <meta property=\"og:title\" id=\"og-title\" content=\"$title_attr\">\n";
    $html .= "    <meta property=\"og:description\" id=\"og-description\" content=\"$desc_attr\">\n";
    $html .= "    <meta property=\"og:image\" id=\"og-image\" content=\"$img_attr\">\n";

    $html .= "\n    <!-- Twitter -->\n";
    $html .= "    <meta name=\"twitter:card\" content=\"summary_large_image\">\n";
    $html .= "    <meta name=\"twitter:url\" id=\"twitter-url\" content=\"$url_attr\">\n";
    $html .= "    <meta name=\"twitter:title\" id=\"twitter-title\" content=\"$title_attr\">\n";
    $html .= "    <meta name=\"twitter:description\" id=\"twitter-description\" content=\"$desc_attr\">\n";
    $html .= "    <meta name=\"twitter:image\" id=\"twitter-image\" content=\"$img_attr\">\n";

    if ($schema) {
        $html .= "\n    <script type=\"application/ld+json\">\n" . json_encode($schema, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES) . "\n    </script>\n";
    }

    return $html;
}

// Only echo if included
if (basename($_SERVER['PHP_SELF']) !== 'meta_tags.php') {
    echo getMetaTags();
}
