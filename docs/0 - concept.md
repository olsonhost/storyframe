I really like this idea, particularly because you're approaching it as a **software engineering project rather than a video production project.** That distinction is what makes it feasible without derailing the publication of Lorelei.

What you're essentially describing is an **Automated Illustrated Audiobook Production Engine**. Lorelei would be its first production, but there is no reason the underlying technology couldn't eventually be used to produce content for AtomicFlix, future novels, or even illustrated versions of public-domain books.

More importantly, this is a nice intermediate step between the novel and the cinematic universe. By the time we've produced the ten-hour companion video, we could also have:

- A library of potentially 2,000–3,000 illustrations of the Lorelei universe.
- Established visual representations of every major and minor character.
- Consistent visual representations of locations, costumes, vehicles, weapons and technology.
- A complete, time-indexed visual storyboard of Season One.
- A collection of assets for book promotion, music videos, websites and social media.
- A substantial amount of preproduction material for an eventual cinematic adaptation.

And we could be accumulating all of this while you're working on something else, rather than sitting in front of Fliki manually producing scenes.

I would establish one guiding principle for the whole project:

**We are building a machine that produces illustrated audiobooks. We are not manually producing an illustrated audiobook.**

That distinction should govern every architectural decision we make.

## **1. The technology: Do we actually need Fliki?**

I've looked at the current Fliki API documentation, and there is one potentially important limitation.

Fliki publicly documents API endpoints for video generation, template-based generation, audio generation and text-to-speech. API usage draws from the same credit allowance as the regular application, which fits your budgeting idea perfectly.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://developer.fliki.ai\&sz=32)

Fliki+1



However, I couldn't confirm public API support for all three capabilities we specifically need:

- Standalone still-image generation using the latest image models.
- Programmatic creation and management of character profiles.
- Referencing multiple established characters in individual image-generation requests.

Fliki clearly supports reference-image generation through its regular application, but that doesn't necessarily mean all those features are exposed through its API.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://fliki.ai\&sz=32)

Fliki+1



Fortunately, we don't actually need Fliki to do everything. In fact, because we're producing still images and already have our finished narration, we can bypass most of what Fliki does.

| Component                      | Proposed technology                       |
| ------------------------------ | ----------------------------------------- |
| Understanding the novel        | OpenAI API                                |
| Audiobook synchronization      | ElevenLabs Forced Alignment               |
| Scene selection                | OpenAI API                                |
| Visual continuity planning     | OpenAI API                                |
| Image prompt generation        | OpenAI API                                |
| Character reference generation | Image generation API                      |
| Scene image generation         | Fliki, OpenAI, Gemini or another provider |
| Job management                 | SQLite                                    |
| Control scripts                | Python                                    |
| Quality assessment             | Multimodal AI                             |
| Video assembly                 | FFmpeg                                    |
| Configuration                  | YAML and `.env`                           |
| Manual intervention            | CLI and editable files                    |

OpenAI's image API already supports supplying multiple reference images when generating new images. Google's Gemini image models also offer reference-based generation and character consistency capabilities. Neither requires us to build character profiles in a separate web application.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://developers.openai.com\&sz=32)

OpenAI API+1



I would therefore make the image generation component **provider-agnostic** from the beginning. Fliki could be our preferred provider if its API supports what we need, but it shouldn't be an architectural dependency.

We could even incorporate your local ComfyUI installation on the NVIDIA machine as another image-generation provider eventually.

## **2. The overall production pipeline**

**Source material**

Six Markdown manuscripts + six MP3 files

**Book analysis and audio alignment**

Story bible, characters, locations, word timestamps

**Asset registry**

Characters, costumes, locations, reference images

**AI director**

Scene selection, duration, continuity, composition

**Production database**

1,200–3,600 independently editable image jobs

**Budget-controlled generation worker**

API requests, image downloads, usage accounting, retries

**AI quality control + optional human review**

Approve, revise, regenerate or substitute images

**FFmpeg production engine**

Timestamped images + original, unmodified narration

**The Lorelei Illustrated Audiobook**

Six feature-length companion videos

Every stage should be independently executable, repeatable, interceptable and recoverable after a failure.

We should be able to shut the computer off halfway through production, turn it back on two weeks later, and resume exactly where we left off.

## **3. Synchronizing the images with the audiobook**

This is probably the easiest potentially difficult problem to solve.

ElevenLabs now has an API specifically designed for this purpose called **Forced Alignment**.

We supply an existing audio recording and the original manuscript text, and it returns timestamps for every word and character, along with alignment confidence information. We don't need to regenerate a single second of our existing audiobook.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://elevenlabs.io\&sz=32)

ElevenLabs Documentation+1



We've already done something conceptually similar with the Asbestos School Tools project, using ElevenLabs transcription and associating text with individual slides. This would essentially be the reverse: establishing the spoken text's timing and then deciding which slides to create for it.

The local script would normalize the Markdown, remove non-narrated comments and annotations, and align the text with the corresponding MP3.

The resulting data might look something like this (illustrative timings):

| Start        | End          | Text                                        |
| ------------ | ------------ | ------------------------------------------- |
| 00:14:32.100 | 00:14:35.200 | Blackrush looked at Lorelei.                |
| 00:14:35.200 | 00:14:37.900 | She was sitting on the hood of the Javelin. |
| 00:14:37.900 | 00:14:41.300 | The city was unusually quiet that evening.  |
| 00:14:41.300 | 00:14:44.800 | Nothing ever happens around here.           |

The AI director can then decide whether those four sentences merit one image, two images or four images.

The important thing is that **the AI chooses the narrative boundaries, but our software calculates the exact timestamps** from the alignment data.

We wouldn't trust an LLM to estimate how long a paragraph takes to narrate.

## **4. The AI director: More than just chopping up a book**

I would approach the initial book analysis in several passes.

### **Pass A — The entire novel**

The AI reads all six books and generates a structured production bible, containing character histories, physical descriptions, locations, chronological events, costume changes, injuries, relationships, important props, lighting conditions and visual continuity requirements.

This is important because a scene in Book Five might depend upon something established in Book Two.

### **Pass B — Individual chapters and narrative scenes**

The AI identifies logical scenes, determining who is present, where they are, what time of day it is, what is happening and the emotional atmosphere.

### **Pass C — Individual shots**

The AI breaks those narrative scenes into illustrated shots using its judgment about pacing.

Rather than giving it a hard requirement to generate an image every 20 seconds, we give it directorial instructions.

| Narrative content                | Suggested duration |
| -------------------------------- | ------------------ |
| Rapid combat or action           | 3–8 seconds        |
| Chase or suspense sequence       | 5–12 seconds       |
| Character dialogue               | 10–25 seconds      |
| General narration                | 15–30 seconds      |
| Establishing shot                | 20–40 seconds      |
| Introspection or emotional scene | 30–60 seconds      |
| Particularly tranquil scene      | 60+ seconds        |

For example, imagine an illustrated sequence from Moving Day:

Illustrative storyboard — not actual manuscript timings

[Big City Night 1981 – Newretro.Net](https://images.openai.com/static-rsc-4/KbcGwryjzXYcQvQ_W4n9ki_Ma-OcT9_48u8f_5W-AOMhjxLD7VLqTVCzY5xLdf9YaJNaDf3ImqQ0KFZ20ZlqQZGk6Gyd-vBxlubZC7gAq32KOpVoQiUsUhqnyRD705yy-lozozirKPpZm8SfdB4zodD9flllDaiOcr4YN8JQvKQ?purpose=inline)

**The quiet city**

00:00–00:25 · 25 seconds

Wide establishing shot. A seemingly uneventful evening.

[Night Drive 1987 – Newretro.Net](https://images.openai.com/static-rsc-4/Rh6BMjALo_r7BNjJGytWV1532AbEinqV3C1WFrQ5A8RrkKV3_ptjK3eUs94Yl4kKFyjaWD2UBNrFoBV3eNIPhrIxaW9fQhZAjFvfFtLnCgz5hAGD7ELWAAFIhmNIVz3vp5XxBf9ZT-Flrcun7H-06GQIhLQ9MffBzQIfco5032c?purpose=inline)

**Inside the Javelin**

00:25–00:43 · 18 seconds

Relaxed conversation during the patrol.

[ターミネーター2の予告編 (デデンデッデデデ！)｜ぐらぼま (大破轟沈入渠中)](https://images.openai.com/static-rsc-4/7wUj0fld_q-hFwlrxMoNokkuqtJQ692nszOaE9b4Kw7-MNLNqKVz3L6-MvWODim5gkPOMN58lZq0wOPtu7DGkR4ADe6FtvEBgzASj0m-SFysQ2ZRXFnn0hq7A541TRJ5S-IwwntWbBo5At_9rssbfRd9ZsBnu_M3wDPSbRNBxXM?purpose=inline)

**Something unexpected**

00:43–00:48 · 5 seconds

Sudden change in atmosphere.

[Free Retro City Lights Stock Music | Download Song at StockTune](https://images.openai.com/static-rsc-4/Zi3ufSnBXR9yQDAwjmsX2sgigZQPS_22uvEKFj_2c1JEoccG5eBVJdbtElSRioQbx4-cn9Q0wRa4GpUwbzPQOO-oMJyC14j-OCb5989FsPJK4SKIBlfhTBGbXT1uOmu0LgKQ_a_x_UVWjAEnNthGy3axmLeel6_LZT3n6yrXsWo?purpose=inline)

**The chase begins**

00:48–00:52 · 4 seconds

Dynamic action composition.

[Urban Muscle Car Chase Through City Streets at Dusk - PromptGather.io](https://images.openai.com/static-rsc-4/UkiiDdpQ0X0Pwe4chYFXjWi9dVl9tBnsEO0wfMOg3bkL_SKRSzsLEcvKNJGRHV3XwS60OcCZi1zxhOn7Djkb6hlAk96lXoLzUaGpE8CUD2QpAUe4GkqcSkKxOQ3ZlL3s0PA-ewXlL4jM79HGmsxy9Ki22PAQKKWMo0JN45hvb3c?purpose=inline)

**Escalation**

00:52–00:58 · 6 seconds

Another dramatic perspective.

These are merely visual references, not our actual character or vehicle designs, but you get the idea.

The director should also understand that **not every image needs to depict the literal narration**.

Sometimes a close-up of a hand, a deserted corridor, a clock on the wall, the exterior of the Gamora building or even Junior's mop would be a much better image than repeatedly showing two people talking.

That kind of visual variety will distinguish this from an ordinary AI-generated slideshow.

## **5. The character registry — and something even more useful**

I absolutely agree with your idea of maintaining character definitions, but I would expand the concept to a generalized **Visual Asset Registry**.

Characters are only one category of reusable visual asset.

| Asset type        | Examples                                        |
| ----------------- | ----------------------------------------------- |
| Character         | Lorelei, Blackrush, Ebony, Nadine               |
| Character variant | Cowboy Lorelei, civilian Ebony, 1970s Blackrush |
| Location          | Gamora lobby, underground complex, university   |
| Vehicle           | The Javelin                                     |
| Prop              | Blackrush's axe, Junior's mop                   |
| Creature          | The Proxy, robot soldiers                       |
| Costume           | Lorelei's patrol outfit, superhero uniforms     |
| Visual style      | 1987 city, 1970s flashback, cinematic horror    |

Each asset could have its own description, reference images, generated samples, approval status and revision history.

### **Character variants**

Rather than creating entirely separate characters for every variation, we could establish a parent-child relationship.

**LORELEI**

Master character identity

Approved

Facial features, physique, hair, permanent tattoos and four original reference photographs.

**Lorelei — Patrol**

Signature superhero attire, mask and accessories

**Lorelei — Civilian**

Casual 1980s streetwear, no mask

**Lorelei — Cowboy**

Western attire, cowboy hat and boots

**Lorelei — 1985**

Younger appearance, period-appropriate tattoos

**Lorelei — Battle Damaged**

Established costume with dirt and continuity-specific damage

Each variant inherits the master character's identity but overrides specific visual characteristics.

We could define these assets using YAML files, which would be particularly convenient to edit in a JetBrains IDE.

For example:

```
id: lorelei-cowboy
type: character_variant
parent: lorelei
name: Cowboy Lorelei
revision: 1

description: >
  Lorelei wearing a black western hat,
  dark leather vest, western boots and
  period-appropriate accessories.

preserve:
  - facial_identity
  - physique
  - hair
  - tattoos

references:
  - references/lorelei/front.jpg
  - references/lorelei/profile.jpg
  - references/lorelei/portrait.jpg
  - references/lorelei/full-body.jpg

approved_samples:
  - assets/lorelei-cowboy/front.png
  - assets/lorelei-cowboy/three-quarter.png

status: approved
```

These would be **our own character profiles**, independent of any image generation service.

If we switch from Fliki to another provider halfway through the production, we still own all the definitions and reference assets.

There is another benefit: an AI model may not understand what "the Javelin" is when it reads our book, but our image-generation engine will know exactly what reference images to attach whenever the director requests the Javelin.

## **6. The virtual cinematographer**

I would separate the responsibilities of selecting a scene and composing its image.

The AI director determines **what we should see**. The AI cinematographer determines **how we should see it**.

A director's instruction might be:

> Lorelei sits on the hood of the Javelin, looking bored while Blackrush talks.

The cinematographer expands that instruction into a structured shot definition:

```
shot_id: b01-c03-s0042

characters:
  - lorelei-patrol
  - blackrush-patrol

location: downtown-city-night

props:
  - javelin

shot_type: medium_wide
camera_angle: low_three_quarter
lighting: neon_and_streetlights
mood: boredom_with_subtle_tension
era: 1987

duration_ms: 18450

style: lorelei-cinematic-v1

continuity:
  - lorelei_not_wearing_mask
  - javelin_parked
  - pavement_dry
  - blackrush_standing
```

Our software then assembles the final image-generation prompt from the shot definition, asset descriptions, style bible and approved reference images.

This provides several levels of control. We could change the camera angle without changing the characters, change Lorelei's attire without rewriting the scene, or change the entire production's visual style without asking the AI to reread the novel.

It also lets us introduce some rules specific to Lorelei. For instance, the director should understand your recurring "special place" narrative device and cut away from certain fights rather than attempting to literally illustrate everything.

## **7. Database architecture and job management**

SQLite would be perfect for this. We don't need a web server, MySQL server, frontend framework or cloud infrastructure.

I would start with approximately ten tables.

| Table              | Purpose                                    |
| ------------------ | ------------------------------------------ |
| `projects`         | Production definitions                     |
| `books`            | Manuscripts and associated MP3 files       |
| `alignments`       | Narration timing data                      |
| `scenes`           | Larger narrative scenes                    |
| `shots`            | Individual storyboard images and durations |
| `assets`           | Characters, locations, props and variants  |
| `asset_references` | Reference and approved sample images       |
| `jobs`             | Production work queue                      |
| `job_attempts`     | Complete generation and revision history   |
| `usage_ledger`     | API tokens, credits and costs              |

### **Job statuses**

I like your proposed numbering. I would extend it slightly.

**0**

**Created**

Defined but not authorized for generation

**1**

**Queued**

Authorized and ready for processing

**3**

**Processing**

API request submitted or being processed

**2**

**Done**

Image successfully generated and downloaded

**9**

**Error**

Generation failed and requires retry or intervention

I would keep the image approval status separate from the job processing status. A generation can be technically successful but creatively unacceptable.

A shot record would contain its start and end timestamps in milliseconds, manuscript excerpt, character and asset IDs, original AI-generated prompt, optional manually revised prompt, negative instructions, provider preferences and the path to its currently approved image.

Each generation attempt would also record the exact submitted prompt, reference images, model version, API response, remote job ID, cost and resulting file.

### **Never overwrite an image**

Even when we regenerate something, I would retain the previous version.

```
images/
  book-01/
    shot-00042/
      v001.png
      v002.png
      v003.png
```

The database determines which version is currently active.

Suppose version 1 was quite good, but we wanted to improve it. Version 2 turned out badly, and version 3 was even worse. We could simply restore version 1 without spending another credit.

Storage is cheap compared to creative work and image-generation credits.

## **8. The command-line interface**

I can envision a very straightforward CLI, similar in philosophy to the tools we've built previously.

Let's give the hypothetical project a working name: **StoryFrame**.

### **Initial preparation**

```
bin/storyframe init lorelei

bin/storyframe import lorelei \
    --text-dir ./manuscripts \
    --audio-dir ./audiobooks

bin/storyframe analyze lorelei
bin/storyframe align lorelei
bin/storyframe assets discover lorelei
```

At this point, we have analyzed the novel, synchronized the narration and discovered the assets we need, but have not generated thousands of images.

### **Establishing visual assets**

```
bin/storyframe assets list

bin/storyframe assets generate lorelei-patrol
bin/storyframe assets generate blackrush-patrol
bin/storyframe assets generate javelin

bin/storyframe assets approve lorelei-patrol --version 2
```

### **Planning the storyboard**

```
bin/storyframe plan lorelei --book 1

bin/storyframe shots list --book 1

bin/storyframe prompts generate --book 1
```

### **Running production**

```
bin/storyframe queue --book 1 --limit 100

bin/storyframe worker --max-jobs 100

bin/storyframe worker --max-credits 50

bin/storyframe worker --max-cost 25.00
```

### **Editing and regenerating**

```
bin/storyframe shot edit 0042

bin/storyframe shot regenerate 0042

bin/storyframe jobs retry --failed

bin/storyframe shot restore 0042 --version 1
```

The `edit` command could export the shot definition to YAML and open it in your preferred editor.

### **Previewing and rendering**

```
bin/storyframe preview --book 1 --chapter 3

bin/storyframe render --book 1

bin/storyframe render --all
```

These are proposed commands, not an implementation yet, but I think this interface would make the entire production extremely manageable.

## **9. Automated quality control**

Here is where I think we can potentially eliminate a tremendous amount of your personal time.

We should have another AI process act as the **quality control inspector**.

When an image is successfully generated, a multimodal AI model receives the image, the original shot definition and the relevant reference images.

It evaluates whether the image satisfies the requirements.

**Shot 0042 — Quality assessment**

Example automated report

Review

Character resemblance

92/100

Costume accuracy

65/100

Location accuracy

94/100

Visual style

96/100

Narrative relevance

91/100

Technical image quality

95/100

**Detected issue**

Lorelei is wearing her mask, but the shot definition specifically calls for her to be unmasked.

**Suggested prompt revision**

Explicitly specify that Lorelei's face is fully visible and that she is not wearing any facial covering.

The scores would be heuristic assessments, not guaranteed measurements of accuracy. Nevertheless, they could be useful for identifying problematic images.

We could give the worker permission to automatically retry an image once if it fails certain requirements, provided the retry remains within the budget.

After that, it goes into a manual review queue.

Ideally, you would only need to look at the exceptions, rather than individually reviewing 2,400 images.

### **Contact sheets**

We could also automatically generate numbered contact sheets containing 24 or 48 images at a time.

[Blade Runner (1982)](https://images.openai.com/static-rsc-4/Iieo7e5otupGsKQmxSZy2chn6_e_HWzFSx08gpZYeGrwfZVeOezk87I1jFTkHiAaAWKKbW42_2E6lyZ8zyuyKpDmEwJwu2py_5AROcJ9HejPUUQrOT7GumHYqg9-hI8JgiIoVQ1xjB5ZnDPBWwZDT3f7dGw-bvuV5Vjfc-K79Ks?purpose=inline)

0041

0042

[Neon 2D Locations](https://images.openai.com/static-rsc-4/L5g3Vw-icry0KTTg0pwlG9BTLKHxI7Jb8KXQQgH92TGtV0uyJQcqedlLyVnn1C-PDdEpp7dCgITwz4euvVloODPbyvCQI_qZRtvNWQDZbVmREfBEwh1M5rV-IKm98GwaRz4WTs_lXdVz9D188AI235DtretLrls6rtBIeqNkj-Y?purpose=inline)

0043

[Discover the Magic of Dev Automation](https://images.openai.com/static-rsc-4/iQPw8cwjOqDSB8KgNvDr4CGbK9Ie64pEp2SeZ_5n8wYp0kqP3hLC-At6Cmc4diJHolL6mrueXaC1p0vCxT6OOdJ2TftjBvp9W9PDzfMBbrJXqeRiN-zYmAgi2IkeYKTGs1Kq_MMT1iCZup5zvK2_eaZVso6usyQhKH4LXEQ-C5c?purpose=inline)

0044

[Bunt maszyn na ekranie – najciekawsze filmy](https://images.openai.com/static-rsc-4/IYVCymagL1VvfOyeK_w3AZU0wFWv-7ofhFgDtbRMObeSmtNxY4Mkk0DJgRwHIv7yPbW5seVpyQyU5Tf8x4CnY6s0xtpNxs5dl2CPfRkqNYk1pxvhTygnqnJWXjbuSPgHYJ_h7MqwCwQkjClkpFymxY9FFOrTdS-QY7IARqKxM-o?purpose=inline)

0045

[Prophecy League | Competitive Gears of War Platform](https://images.openai.com/static-rsc-4/7fw31NNOzmKw8BPtMAX5YIXx7qbi2gtksCz4x6-6zSf5kFtAL3Ujux6pdJlga7kTmczk-MF9lD6LP2mByuw3KdoVB-qhhUeJK5ZjzP-OwNinCZIiNNL8wbsZ_80YniXc4Ddg9SwGHwabVZQ4kzlG1n6v_LfQIEJ889Nj1VpZ-54?purpose=inline)

0046

Illustration of a numbered production contact sheet

You could glance at a contact sheet and immediately decide that images 0042 and 0045 need attention.

```
bin/storyframe review contact-sheet --book 1

bin/storyframe shot flag 0042 0045
```

No web-based UI necessary.

## **10. Production costs and budgeting**

The total number of images will depend heavily on how aggressively we want the AI director to cut between shots.

10-second average

**3,600 images**

15-second average

**2,400 images**

20-second average

**1,800 images**

25-second average

**1,440 images**

30-second average

**1,200 images**

45-second average

**800 images**

Based on 600 minutes of narration, excluding regeneration attempts.

I suspect that a 15–20-second average would strike a good balance. That's approximately 1,800–2,400 images.

Fliki's published image credit costs vary by model, so the choice of image generation provider and model could have a considerable impact on our total costs.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://fliki.ai\&sz=32)

Fliki+1



I've put together a little interactive cost estimator so you can experiment with different assumptions.

### **StoryFrame production calculator**

Audiobook length (minutes)

Average image duration

**16 seconds**

Additional regeneration allowance

**20%**

Cost per generation ($)

Credits per generation

Available credits per month

Storyboard images

# **2,250**

Total generations

# **2,700**

Estimated image cost

# **$270.00**

Total credits

# **2,700**

Production at monthly credit allowance

# **6 monthly credit allocations**

Illustrative budgeting assumptions, not provider price quotations. Excludes asset development, text analysis, audio alignment and quality-control API expenses.

### **The usage ledger**

I would make the budget management system a first-class component, rather than something we add at the end.

It should distinguish actual usage from estimated usage, since not every API necessarily reports its billing information in the response.

We could establish configuration settings such as:

```
budget:
  monthly_credit_limit: 500
  daily_credit_limit: 100
  reserve_credits: 25
  max_concurrent_jobs: 3
  auto_retry_limit: 1
  stop_on_budget_limit: true
```

The worker would reserve the estimated cost of an API request before submitting it, reconcile the charge afterwards where possible, and stop before exceeding the configured budget.

We could run a command that reports something like:

Example CLI production report

## **LORELEI — Production status**

# **34.2%**

820 of 2,400 images approved

Moving Day

400 / 400

Savant

400 / 400

Psyche

20 / 400

Womp Womp

0 / 400

The Proxy

0 / 400

Showdown

0 / 400

Monthly credits consumed

## **425 / 500**

Credits remaining

## **75**

Jobs requiring attention

## **7**

Production errors

## **2**

We could potentially spread this entire project across several months without any particular urgency.

## **11. We don't necessarily need to generate every image**

There is another optimization worth considering.

Suppose Blackrush is having a conversation with Ebony in their living room. Over two minutes, the AI director decides that we need eight different shots.

Those eight shots might only require five original images:

- A wide shot of the living room.
- A close-up of Ebony.
- A close-up of Blackrush.
- An over-the-shoulder shot.
- A view out the window.

We can return to the same establishing shot or reaction shot more than once, just as a film editor would.

We could let the AI director explicitly request the reuse of an existing shot.

Similarly, the exterior of the Gamora building need not be regenerated every single time somebody enters it, provided the time of day and other conditions are appropriate.

This means that we should distinguish **a timeline shot from a generated image**. There is no reason the relationship must always be one-to-one.

That could save us a significant number of credits while actually improving visual continuity.

## **12. Video assembly**

The final assembly process should be relatively trivial compared to everything else.

The database already knows precisely which image appears at which point in the audiobook, and FFmpeg can handle everything locally.

I would make the following rendering options configurable:

| Setting          | Default             |
| ---------------- | ------------------- |
| Resolution       | 1920 × 1080         |
| Aspect ratio     | 16:9                |
| Output           | MP4                 |
| Video codec      | H.264               |
| Frame rate       | 24 fps              |
| Image movement   | None                |
| Transitions      | Hard cuts           |
| Narration        | Existing MP3 source |
| Background music | Disabled            |
| Subtitles        | Optional            |
| Chapter markers  | Enabled             |

We could optionally experiment later with subtle Ken Burns effects, slow zooms and dissolves, but I wouldn't make those part of the initial implementation.

Still images can be quite powerful when paired with excellent narration.

I would produce six separate feature-length MP4 files rather than exclusively producing a single ten-hour MP4. We could still offer a combined edition later.

That would give us six illustrated audiobook episodes for AtomicFlix, each corresponding to its own story arc, and also let us begin releasing finished content without waiting for the entire production.

I'd also support rendering a preview with placeholders for incomplete shots, so that we could watch an entire chapter before its image jobs have been completed.

## **13. Proposed project structure**

I'd make this an entirely independent Python project rather than incorporating it into AtomicFlix.

```
storyframe/
├── .env
├── pyproject.toml
├── bin/
│   └── storyframe
├── config/
│   ├── providers.yaml
│   └── defaults.yaml
├── docs/
│   ├── ROADMAP.md
│   └── ARCHITECTURE.md
├── src/
│   └── storyframe/
│       ├── cli/
│       ├── alignment/
│       ├── analysis/
│       ├── director/
│       ├── cinematographer/
│       ├── assets/
│       ├── providers/
│       ├── jobs/
│       ├── quality/
│       ├── accounting/
│       └── renderer/
├── prompts/
│   ├── analyze-book.md
│   ├── discover-assets.md
│   ├── direct-scene.md
│   ├── compose-shot.md
│   └── inspect-image.md
└── projects/
    └── lorelei/
        ├── project.yaml
        ├── storyframe.sqlite
        ├── manuscripts/
        ├── audio/
        ├── alignments/
        ├── bible/
        ├── assets/
        ├── images/
        ├── reviews/
        └── output/
```

I would keep all the system prompts as editable Markdown files outside of the actual Python code.

That would allow us to improve the intelligence and creativity of our virtual production team without making any code changes.

It would also make StoryFrame reusable. We could eventually point it at *City at World's End*, *Futility*, or another original Atomic Zone story with a completely different style bible.

## **14. A development roadmap**

Given our primary objective of publishing Lorelei, I would be rather disciplined about how far we take this experiment initially.

**0**

**Phase 0 — API feasibility experiment**

Test standalone image generation, multiple character references, character consistency, API costs and local image retrieval.

**1**

**Phase 1 — Project foundation**

Python CLI, SQLite database, configuration, provider interfaces and usage ledger.

**2**

**Phase 2 — Manuscript and audio synchronization**

Import the six manuscripts and MP3 files. Produce validated narration timestamps.

**3**

**Phase 3 — Visual asset registry**

Character profiles, variants, locations, props, reference generation and approvals.

**4**

**Phase 4 — AI director and cinematographer**

Analyze the novel, create narrative scenes, select shots and generate structured image prompts.

**5**

**Phase 5 — Production worker**

Budget-controlled API execution, retries, recovery, revisions and image versioning.

**6**

**Phase 6 — Video renderer**

Produce chapter previews and complete synchronized MP4 files using FFmpeg.

**7**

**Phase 7 — Automated quality control**

Image inspection, continuity checks, exception reporting and contact sheets.

**8**

**Phase 8 — Full production**

Process the remaining books gradually using available monthly credits.

### **Phase 0 is especially important**

Before we give Junie a comprehensive development prompt, I would conduct a small API experiment to establish whether we can reliably do what we want.

I would choose three characters — Lorelei, Blackrush and Ebony — along with the Javelin and one location.

Using several reference images, we would generate approximately 20–30 images of different situations, including individual portraits, multiple characters in the same frame, different camera angles, different lighting conditions and interactions with the Javelin.

We would then compare results from whichever image APIs are suitable.

We need to establish whether character consistency is good enough before committing money to thousands of generations. That's the biggest technical uncertainty in this entire project, not the database, the audio synchronization or the video assembly.

## **15. The first proof of concept should be five minutes**

Not a book. Not a chapter. Certainly not ten hours.

Five minutes.

At an average of 15 seconds per image, that is just 20 images.

We could select a passage from Moving Day that contains quiet narration, character dialogue and some action, and run it through the entire pipeline.

## **Minimum viable production**

Narration

# **5 min**

Generated shots

# **20**

Books required

# **1**

Output

# **1080p**

**Acceptance criteria**

&#x20;Characters remain recognizable between images.

&#x20;Images appear at appropriate narrative moments.

&#x20;Individual shots can be regenerated independently.

&#x20;All API usage is recorded.

&#x20;The finished video is assembled automatically.

&#x20;Minimal human intervention is required.

If those five minutes look wonderful, we know that the remaining nine hours and fifty-five minutes are largely a production scaling problem.

## **16. What excites me most about this idea**

I don't think the ten-hour illustrated audiobook is necessarily the most valuable thing that comes out of this project.

I think it might be the **visual production database of the Lorelei cinematic universe**.

Imagine that six months from now, you want to produce a three-minute trailer for the novel.

You already have thousands of images, organized by character, location, narrative event, emotional tone and chronology, along with exact passages from the book and corresponding portions of the audiobook.

We could eventually write commands like:

```
bin/storyframe search "Lorelei and Blackrush"

bin/storyframe search "The Proxy awakens"

bin/storyframe search "Ebony returns to battle"

bin/storyframe search "Gamora underground" \
    --approved-only
```

We could select the most spectacular 30 images from the entire novel, run just those images through image-to-video generation, add one of our original SUNO soundtrack compositions, and assemble a cinematic trailer.

Or find every image of Nadine and use those to produce a character introduction video.

Or take the most dramatic moments from The Proxy and assemble a music video for our ten-minute heavy metal track.

We would no longer be starting from scratch for each creative endeavor. We would have a catalog of established visual assets, and each subsequent production would build upon the previous ones.

In a sense, the book becomes the screenplay, the audiobook becomes the narration, our music becomes the soundtrack, and StoryFrame becomes our virtual art department.

**The novel remains the primary project. Everything else becomes a machine for amplifying it.**

I think that's worth exploring, particularly if we limit our initial ambitions to the API experiment and a five-minute proof of concept. We can satisfy that creative itch without inadvertently committing ourselves to another six-month manual production effort.