/**
 * CreatorStudio - High Performance YouTube Downloader & AI Shorts Maker
 * Client-Side Video Processing, Instant Canvas Export, Subtitles, & PWA
 */

document.addEventListener('DOMContentLoaded', () => {
    // Current Global Video State
    let currentVideoData = null;
    let loadedVideoDuration = 0;
    let subtitleCues = [];
    let selectedAspect = '9:16';
    let selectedShortStyle = 'crop';
    let selectedFocus = 'center';
    let cropLeftPercent = 21.875; // Center 9:16 on 16:9 container
    let selectedCaptionStyle = 'hormozi';
    let selectedCaptionPos = 'bottom';
    let selectedQuality = 'best';
    let isPreviewPlaying = false;
    let loopInterval = null;
    let isRecording = false;

    // DOM Elements - Hero & Form
    const searchForm = document.getElementById('search-form');
    const youtubeUrlInput = document.getElementById('youtube-url');
    const searchBtn = document.getElementById('search-btn');
    const pasteBtn = document.getElementById('paste-btn');
    const samplePills = document.querySelectorAll('.sample-pill');
    const workspacePanel = document.getElementById('workspace-panel');

    // DOM Elements - Media Viewport & Player
    const videoThumbnail = document.getElementById('video-thumbnail');
    const liveVideoPlayer = document.getElementById('live-video-player');
    const previewPlayBtn = document.getElementById('preview-play-btn');
    const playIcon = document.getElementById('play-icon');
    const cropOverlayBox = document.getElementById('crop-overlay-box');
    const mediaViewportContainer = document.getElementById('media-viewport-container');
    const videoDuration = document.getElementById('video-duration');
    const videoTitle = document.getElementById('video-title');
    const videoAuthor = document.getElementById('video-author');
    const videoViews = document.getElementById('video-views');
    const videoDesc = document.getElementById('video-desc');
    const copyVideoLinkBtn = document.getElementById('copy-video-link-btn');
    const nativeShareBtn = document.getElementById('native-share-btn');

    // DOM Elements - Tabs
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    const mobileNavItems = document.querySelectorAll('.mobile-nav-item');

    // DOM Elements - Shorts Studio Controls
    const aspectCards = document.querySelectorAll('.aspect-card');
    const shortsStyleCards = document.querySelectorAll('.shorts-style-card');
    const focusPills = document.querySelectorAll('.focus-pill');
    const startTimeSlider = document.getElementById('shorts-start-time');
    const durationSlider = document.getElementById('shorts-duration');
    const startTimeVal = document.getElementById('start-time-val');
    const durationVal = document.getElementById('duration-val');
    const durPills = document.querySelectorAll('.dur-pill');
    const loopPreviewBtn = document.getElementById('loop-preview-btn');
    const shortsCaptionsCard = document.getElementById('shorts-captions-card');
    const captionsOptionsPanel = document.getElementById('captions-options-panel');
    const captionStyleCards = document.querySelectorAll('.caption-style-card');
    const positionPills = document.querySelectorAll('.pos-pill');
    const videoSpeedSelect = document.getElementById('video-speed-select');
    const videoFilterSelect = document.getElementById('video-filter-select');
    const instantExportBtn = document.getElementById('instant-export-btn');
    const processBtn = document.getElementById('process-btn');
    const exportCanvas = document.getElementById('export-canvas');

    // DOM Elements - Video & Audio Downloader
    const qualityOptions = document.querySelectorAll('.quality-option');
    const streamsGrid = document.getElementById('streams-grid');
    const videoCaptionsCard = document.getElementById('video-captions-card');
    const videoDownloadBtn = document.getElementById('video-download-btn');
    const mp3DownloadBtn = document.getElementById('mp3-download-btn');
    const directAudioStreamBox = document.getElementById('direct-audio-stream-box');

    // DOM Elements - Thumbnails & Tags
    const thumbnailGalleryGrid = document.getElementById('thumbnail-gallery-grid');
    const tagsPillCloud = document.getElementById('tags-pill-cloud');
    const copyAllTagsBtn = document.getElementById('copy-all-tags-btn');
    const metaVideoId = document.getElementById('meta-video-id');
    const metaChannelName = document.getElementById('meta-channel-name');
    const metaViews = document.getElementById('meta-views');

    // DOM Elements - Progress Modal
    const progressModal = document.getElementById('progress-modal');
    const progressStatus = document.getElementById('progress-status');
    const progressDetail = document.getElementById('progress-detail');
    const progressbarFill = document.getElementById('progressbar-fill');
    const progressPercent = document.getElementById('progress-percent');
    const cancelProgressBtn = document.getElementById('cancel-progress-btn');

    // DOM Elements - Gallery History
    const galleryGrid = document.getElementById('gallery-grid');
    const clearHistoryBtn = document.getElementById('clear-history-btn');

    // DOM Elements - PWA Install
    const pwaInstallBtn = document.getElementById('pwa-install-btn');
    let deferredPrompt = null;

    // Helper: Format seconds to MM:SS
    function formatTime(seconds) {
        const m = Math.floor(seconds / 60);
        const s = Math.floor(seconds % 60);
        return `${m}:${s < 10 ? '0' : ''}${s}`;
    }

    // --- TAB SWITCHING LOGIC ---
    function switchTab(tabId) {
        tabBtns.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tabId);
        });
        tabContents.forEach(content => {
            content.classList.toggle('active', content.id === tabId);
        });
        
        // Show/hide visual crop overlay box only on shorts-tab
        if (cropOverlayBox) {
            cropOverlayBox.style.display = (tabId === 'shorts-tab') ? 'flex' : 'none';
        }
    }

    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => switchTab(btn.dataset.tab));
    });

    mobileNavItems.forEach(item => {
        item.addEventListener('click', (e) => {
            const target = item.dataset.tabTarget;
            mobileNavItems.forEach(i => i.classList.remove('active'));
            item.classList.add('active');

            if (target === 'hero') {
                window.scrollTo({ top: 0, behavior: 'smooth' });
            } else if (target === 'gallery') {
                document.getElementById('gallery-section').scrollIntoView({ behavior: 'smooth' });
            } else {
                switchTab(target);
                if (workspacePanel.style.display !== 'none') {
                    workspacePanel.scrollIntoView({ behavior: 'smooth' });
                }
            }
        });
    });

    // --- CLIPBOARD PASTE & SAMPLE BUTTONS ---
    if (pasteBtn) {
        pasteBtn.addEventListener('click', async () => {
            try {
                const text = await navigator.clipboard.readText();
                if (text) {
                    youtubeUrlInput.value = text.trim();
                    fetchVideoMetadata(text.trim());
                }
            } catch (err) {
                youtubeUrlInput.focus();
            }
        });
    }

    samplePills.forEach(pill => {
        pill.addEventListener('click', () => {
            const url = pill.dataset.url;
            youtubeUrlInput.value = url;
            fetchVideoMetadata(url);
        });
    });

    // --- FETCH VIDEO METADATA ---
    searchForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const url = youtubeUrlInput.value.trim();
        if (url) {
            fetchVideoMetadata(url);
        }
    });

    async function fetchVideoMetadata(url) {
        // UI Loading State
        searchBtn.disabled = true;
        searchBtn.innerHTML = `<span class="spinner-inline"></span> Fetching...`;

        try {
            let res = await fetch('/api/metadata', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url })
            });

            // Fallback to /metadata if Vercel serverless folder rewrite behaves differently
            let contentType = res.headers.get('content-type') || '';
            if (!contentType.includes('application/json')) {
                res = await fetch('/metadata', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url })
                });
                contentType = res.headers.get('content-type') || '';
            }

            if (!contentType.includes('application/json')) {
                const text = await res.text();
                throw new Error(`Server returned unexpected format: ${text.substring(0, 120)}`);
            }

            const data = await res.json();
            if (!res.ok || data.error) {
                throw new Error(data.error || 'Failed to fetch video streams');
            }

            currentVideoData = data;
            loadedVideoDuration = data.duration || 60;

            // Populate Metadata
            videoTitle.textContent = data.title || 'Untitled Video';
            videoAuthor.textContent = data.uploader || 'Creator';
            videoViews.innerHTML = `<i data-lucide="eye"></i> ${data.view_count ? data.view_count.toLocaleString() : 'N/A'} views`;
            videoDesc.textContent = data.description || 'No description provided.';
            videoDuration.textContent = data.duration_str || formatTime(loadedVideoDuration);

            // Populate Thumbnail
            const defaultThumb = data.thumbnail || (data.thumbnails && data.thumbnails[0]?.url) || '';
            videoThumbnail.src = defaultThumb;
            videoThumbnail.style.display = 'block';

            // Configure Video Player
            if (data.preview_stream_url) {
                // Use proxy to prevent canvas CORS security tainting
                const proxyUrl = `/api/stream-proxy?url=${encodeURIComponent(data.preview_stream_url)}`;
                liveVideoPlayer.src = proxyUrl;
                liveVideoPlayer.load();
            }

            // Configure Sliders
            startTimeSlider.max = Math.max(1, Math.floor(loadedVideoDuration) - 5);
            startTimeSlider.value = 0;
            startTimeVal.textContent = `0s (00:00)`;

            durationSlider.max = Math.min(60, Math.floor(loadedVideoDuration));
            durationSlider.value = Math.min(30, Math.floor(loadedVideoDuration));
            durationVal.textContent = `${durationSlider.value}s`;

            // Populate Progressive Direct Streams
            populateStreamsGrid(data.progressive_formats || []);

            // Populate Audio Stream
            populateAudioTab(data.best_audio_url, data.audio_formats || []);

            // Populate HD Thumbnails
            populateThumbnailsTab(data.thumbnails || [], data.id);

            // Populate SEO Tags
            populateTagsTab(data.tags || [], data);

            // Show Workspace & Scroll
            workspacePanel.style.display = 'grid';
            cropOverlayBox.style.display = 'flex';
            workspacePanel.scrollIntoView({ behavior: 'smooth', block: 'start' });

            // Fetch Timed Subtitles in background
            fetchSubtitles(url);

            // Refresh Lucide Icons
            if (typeof lucide !== 'undefined') lucide.createIcons();

        } catch (err) {
            alert('Error fetching video: ' + err.message + '\nPlease ensure the link is a valid public YouTube video.');
        } finally {
            searchBtn.disabled = false;
            searchBtn.innerHTML = `<i data-lucide="sparkles"></i> <span>Fetch Video</span>`;
            if (typeof lucide !== 'undefined') lucide.createIcons();
        }
    }

    // Fetch Subtitles
    async function fetchSubtitles(url) {
        try {
            let res = await fetch('/api/subtitles', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url, lang: 'en' })
            });
            let contentType = res.headers.get('content-type') || '';
            if (!contentType.includes('application/json')) {
                res = await fetch('/subtitles', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url, lang: 'en' })
                });
            }
            const subData = await res.json();
            subtitleCues = subData.cues || [];
        } catch (e) {
            subtitleCues = [];
        }
    }

    // Populate Progressive Streams (Tab 2)
    function populateStreamsGrid(formats) {
        streamsGrid.innerHTML = '';
        if (!formats || formats.length === 0) {
            streamsGrid.innerHTML = `<p class="checkbox-desc">High-speed server rendering will merge full 1080p stream upon download.</p>`;
            return;
        }

        formats.forEach(f => {
            const card = document.createElement('div');
            card.className = 'stream-card';
            card.innerHTML = `
                <div class="stream-info-col">
                    <span class="stream-res-tag">${f.resolution}</span>
                    <span class="stream-size">${f.filesize_mb ? f.filesize_mb + ' MB' : 'Fast stream'} • MP4</span>
                </div>
                <a href="${f.url}" download="${(currentVideoData?.title || 'video')}.mp4" class="btn-stream-dl" target="_blank" rel="noopener">
                    <i data-lucide="download"></i> Download MP4
                </a>
            `;
            streamsGrid.appendChild(card);
        });
    }

    // Populate Audio Tab (Tab 3)
    function populateAudioTab(bestAudioUrl, audioFormats) {
        directAudioStreamBox.innerHTML = '';
        if (bestAudioUrl) {
            directAudioStreamBox.innerHTML = `
                <a href="${bestAudioUrl}" download="${(currentVideoData?.title || 'audio')}.mp3" class="btn-secondary-sm" style="display: inline-flex; padding: 0.75rem 1.25rem;" target="_blank" rel="noopener">
                    <i data-lucide="download"></i> Direct High-Speed Audio Stream
                </a>
            `;
        }
    }

    // Populate HD Thumbnails (Tab 4)
    function populateThumbnailsTab(thumbnails, videoId) {
        thumbnailGalleryGrid.innerHTML = '';
        const list = (thumbnails && thumbnails.length > 0) ? thumbnails : [
            { quality: '1080p Full HD (MaxRes)', url: `https://img.youtube.com/vi/${videoId}/maxresdefault.jpg` },
            { quality: '720p HD (HQ)', url: `https://img.youtube.com/vi/${videoId}/hqdefault.jpg` },
            { quality: '480p Medium (MQ)', url: `https://img.youtube.com/vi/${videoId}/mqdefault.jpg` },
            { quality: '360p Standard (SD)', url: `https://img.youtube.com/vi/${videoId}/sddefault.jpg` }
        ];

        list.forEach(t => {
            const card = document.createElement('div');
            card.className = 'thumb-card';
            card.innerHTML = `
                <div class="thumb-img-wrapper">
                    <img src="${t.url}" class="thumb-preview-img" alt="${t.quality}" loading="lazy">
                    <span class="thumb-quality-badge">${t.quality}</span>
                </div>
                <div class="thumb-footer">
                    <a href="${t.url}" download="thumbnail_${videoId}.jpg" target="_blank" rel="noopener" class="btn-thumb-dl">
                        <i data-lucide="download"></i> Download HD
                    </a>
                    <button type="button" class="btn-thumb-copy" data-url="${t.url}" title="Copy Image URL">
                        <i data-lucide="copy"></i>
                    </button>
                </div>
            `;
            thumbnailGalleryGrid.appendChild(card);
        });

        thumbnailGalleryGrid.querySelectorAll('.btn-thumb-copy').forEach(btn => {
            btn.addEventListener('click', () => {
                navigator.clipboard.writeText(btn.dataset.url);
                btn.innerHTML = `<i data-lucide="check"></i>`;
                setTimeout(() => {
                    btn.innerHTML = `<i data-lucide="copy"></i>`;
                    if (typeof lucide !== 'undefined') lucide.createIcons();
                }, 1500);
            });
        });
    }

    // Populate SEO Tags (Tab 5)
    function populateTagsTab(tags, data) {
        tagsPillCloud.innerHTML = '';
        metaVideoId.textContent = data.id || '-';
        metaChannelName.textContent = data.uploader || '-';
        metaViews.textContent = data.view_count ? data.view_count.toLocaleString() : 'N/A';

        if (!tags || tags.length === 0) {
            tagsPillCloud.innerHTML = `<span style="color: var(--text-muted); font-size: 0.88rem;">No hidden tags specified by this creator.</span>`;
            return;
        }

        tags.forEach(tag => {
            const pill = document.createElement('span');
            pill.className = 'tag-pill';
            pill.textContent = tag;
            pill.title = 'Click to copy tag';
            pill.addEventListener('click', () => {
                navigator.clipboard.writeText(tag);
                pill.style.borderColor = 'var(--accent-cyan)';
            });
            tagsPillCloud.appendChild(pill);
        });

        if (copyAllTagsBtn) {
            copyAllTagsBtn.onclick = () => {
                const allTags = tags.join(', ');
                navigator.clipboard.writeText(allTags);
                copyAllTagsBtn.innerHTML = `<i data-lucide="check"></i> Copied All!`;
                setTimeout(() => {
                    copyAllTagsBtn.innerHTML = `<i data-lucide="copy"></i> Copy All Tags`;
                    if (typeof lucide !== 'undefined') lucide.createIcons();
                }, 1800);
            };
        }
    }

    // --- VIDEO PREVIEW PLAYER & LOOP LOGIC ---
    previewPlayBtn.addEventListener('click', togglePreviewPlayback);

    function togglePreviewPlayback() {
        if (!liveVideoPlayer.src) {
            alert('Live preview stream loading... please wait a moment.');
            return;
        }

        if (isPreviewPlaying) {
            pausePreview();
        } else {
            playPreview();
        }
    }

    function playPreview() {
        const start = parseFloat(startTimeSlider.value) || 0;
        liveVideoPlayer.currentTime = start;
        videoThumbnail.style.display = 'none';
        liveVideoPlayer.style.display = 'block';

        liveVideoPlayer.play().then(() => {
            isPreviewPlaying = true;
            playIcon.setAttribute('data-lucide', 'pause');
            if (typeof lucide !== 'undefined') lucide.createIcons();

            // Set up loop boundary check
            const dur = parseFloat(durationSlider.value) || 30;
            const end = start + dur;

            clearInterval(loopInterval);
            loopInterval = setInterval(() => {
                if (liveVideoPlayer.currentTime >= end || liveVideoPlayer.currentTime < start) {
                    liveVideoPlayer.currentTime = start;
                }
            }, 100);
        }).catch(err => {
            console.warn('Auto-play prevented:', err);
        });
    }

    function pausePreview() {
        liveVideoPlayer.pause();
        isPreviewPlaying = false;
        clearInterval(loopInterval);
        playIcon.setAttribute('data-lucide', 'play');
        if (typeof lucide !== 'undefined') lucide.createIcons();
    }

    loopPreviewBtn.addEventListener('click', () => {
        playPreview();
    });

    // --- TIMELINE SLIDERS ---
    startTimeSlider.addEventListener('input', () => {
        const val = parseInt(startTimeSlider.value);
        startTimeVal.textContent = `${val}s (${formatTime(val)})`;

        if (liveVideoPlayer.src && !isPreviewPlaying) {
            liveVideoPlayer.currentTime = val;
        }

        // Keep duration within remaining video
        if (val + parseInt(durationSlider.value) > loadedVideoDuration) {
            const maxDuration = Math.max(5, loadedVideoDuration - val);
            durationSlider.max = Math.min(60, maxDuration);
            if (parseInt(durationSlider.value) > maxDuration) {
                durationSlider.value = maxDuration;
                durationVal.textContent = `${maxDuration}s`;
            }
        }
    });

    durationSlider.addEventListener('input', () => {
        durationVal.textContent = `${durationSlider.value}s`;
    });

    durPills.forEach(pill => {
        pill.addEventListener('click', () => {
            durPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            const targetDur = parseInt(pill.dataset.dur);
            durationSlider.value = Math.min(targetDur, loadedVideoDuration);
            durationVal.textContent = `${durationSlider.value}s`;
        });
    });

    // --- INTERACTIVE DRAGGABLE 9:16 CROP BOX ---
    let isDraggingCrop = false;
    let dragStartX = 0;
    let dragStartLeft = 0;

    function onCropDragStart(clientX) {
        isDraggingCrop = true;
        dragStartX = clientX;
        dragStartLeft = cropLeftPercent;
    }

    function onCropDragMove(clientX) {
        if (!isDraggingCrop) return;
        const containerWidth = mediaViewportContainer.offsetWidth;
        const deltaX = clientX - dragStartX;
        const deltaPercent = (deltaX / containerWidth) * 100;

        let newLeft = dragStartLeft + deltaPercent;
        const cropBoxWidthPercent = (cropOverlayBox.offsetWidth / containerWidth) * 100;
        const maxLeft = 100 - cropBoxWidthPercent;

        newLeft = Math.max(0, Math.min(maxLeft, newLeft));
        cropLeftPercent = newLeft;
        cropOverlayBox.style.left = `${newLeft}%`;

        focusPills.forEach(p => p.classList.remove('active'));
    }

    function onCropDragEnd() {
        isDraggingCrop = false;
    }

    cropOverlayBox.addEventListener('mousedown', (e) => onCropDragStart(e.clientX));
    window.addEventListener('mousemove', (e) => onCropDragMove(e.clientX));
    window.addEventListener('mouseup', onCropDragEnd);

    // Touch Support for Mobile
    cropOverlayBox.addEventListener('touchstart', (e) => {
        if (e.touches.length > 0) onCropDragStart(e.touches[0].clientX);
    }, { passive: true });
    window.addEventListener('touchmove', (e) => {
        if (e.touches.length > 0) onCropDragMove(e.touches[0].clientX);
    }, { passive: true });
    window.addEventListener('touchend', onCropDragEnd);

    // Focus Presets (Left, Center, Right)
    focusPills.forEach(pill => {
        pill.addEventListener('click', () => {
            focusPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            selectedFocus = pill.dataset.focus;

            const containerWidth = mediaViewportContainer.offsetWidth || 400;
            const cropBoxWidth = cropOverlayBox.offsetWidth || 225;
            const cropWidthPercent = (cropBoxWidth / containerWidth) * 100;

            if (selectedFocus === 'left') {
                cropLeftPercent = 0;
            } else if (selectedFocus === 'center') {
                cropLeftPercent = (100 - cropWidthPercent) / 2;
            } else if (selectedFocus === 'right') {
                cropLeftPercent = 100 - cropWidthPercent;
            }
            cropOverlayBox.style.left = `${cropLeftPercent}%`;
        });
    });

    // --- ASPECT RATIO SELECTION ---
    aspectCards.forEach(card => {
        card.addEventListener('click', () => {
            aspectCards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            selectedAspect = card.dataset.aspect;

            if (selectedAspect === '9:16') {
                cropOverlayBox.style.width = '56.25%';
                cropOverlayBox.style.display = 'flex';
                cropOverlayBox.querySelector('.crop-overlay-label').textContent = '9:16 Focus';
            } else if (selectedAspect === '1:1') {
                cropOverlayBox.style.width = '56.25%'; // 1:1 on 16:9
                cropOverlayBox.style.display = 'flex';
                cropOverlayBox.querySelector('.crop-overlay-label').textContent = '1:1 Square';
            } else {
                cropOverlayBox.style.display = 'none';
            }
        });
    });

    // --- SHORTS STYLES (Crop vs Blur BG) ---
    shortsStyleCards.forEach(card => {
        card.addEventListener('click', () => {
            shortsStyleCards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            selectedShortStyle = card.dataset.style;
        });
    });

    // --- CAPTION TOGGLE & STYLES ---
    shortsCaptionsCard.addEventListener('click', () => {
        shortsCaptionsCard.classList.toggle('checked');
        const isChecked = shortsCaptionsCard.classList.contains('checked');
        captionsOptionsPanel.style.display = isChecked ? 'block' : 'none';
    });

    videoCaptionsCard.addEventListener('click', () => {
        videoCaptionsCard.classList.toggle('checked');
    });

    captionStyleCards.forEach(card => {
        card.addEventListener('click', () => {
            captionStyleCards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            selectedCaptionStyle = card.dataset.captionStyle;
        });
    });

    positionPills.forEach(pill => {
        pill.addEventListener('click', () => {
            positionPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            selectedCaptionPos = pill.dataset.pos;
        });
    });

    // Quality selection
    qualityOptions.forEach(opt => {
        opt.addEventListener('click', () => {
            qualityOptions.forEach(o => o.classList.remove('selected'));
            opt.classList.add('selected');
            selectedQuality = opt.dataset.quality;
        });
    });

    // Quick Share & Copy Buttons
    copyVideoLinkBtn.addEventListener('click', () => {
        if (youtubeUrlInput.value) {
            navigator.clipboard.writeText(youtubeUrlInput.value);
            copyVideoLinkBtn.innerHTML = `<i data-lucide="check"></i> Copied!`;
            setTimeout(() => {
                copyVideoLinkBtn.innerHTML = `<i data-lucide="copy"></i> Copy Link`;
                if (typeof lucide !== 'undefined') lucide.createIcons();
            }, 1500);
        }
    });

    nativeShareBtn.addEventListener('click', async () => {
        if (navigator.share && currentVideoData) {
            try {
                await navigator.share({
                    title: currentVideoData.title,
                    text: 'Created with CreatorStudio',
                    url: youtubeUrlInput.value
                });
            } catch (e) {}
        } else {
            navigator.clipboard.writeText(youtubeUrlInput.value);
            alert('Video link copied to clipboard!');
        }
    });

    // =========================================================================
    // CLIENT-SIDE IN-BROWSER EXPORT ENGINE (CANVAS + MEDIARECORDER)
    // Instant Export with zero server delay & full Vercel compatibility!
    // =========================================================================
    instantExportBtn.addEventListener('click', async () => {
        if (!liveVideoPlayer.src) {
            alert('Please wait for the video stream to load.');
            return;
        }

        if (isRecording) return;
        isRecording = true;

        // Show progress modal
        showProgressModal("Rendering Video In-Browser...", "Processing frames directly on your device");
        updateProgress(5, "Preparing canvas & audio pipeline...");

        try {
            const start = parseFloat(startTimeSlider.value) || 0;
            const duration = parseFloat(durationSlider.value) || 30;
            const end = start + duration;
            const speed = parseFloat(videoSpeedSelect.value) || 1.0;
            const filterType = videoFilterSelect.value;
            const addCaptions = shortsCaptionsCard.classList.contains('checked');

            // Set Canvas Dimensions based on Aspect Ratio
            let targetWidth = 720;
            let targetHeight = 1280; // 9:16 Vertical Shorts
            if (selectedAspect === '1:1') {
                targetWidth = 720;
                targetHeight = 720;
            } else if (selectedAspect === '16:9') {
                targetWidth = 1280;
                targetHeight = 720;
            }

            exportCanvas.width = targetWidth;
            exportCanvas.height = targetHeight;
            const ctx = exportCanvas.getContext('2d');

            // Pause live player and set playback parameters
            liveVideoPlayer.pause();
            liveVideoPlayer.playbackRate = speed;
            liveVideoPlayer.currentTime = start;

            // Wait for seek to complete
            await new Promise(resolve => {
                liveVideoPlayer.onseeked = () => resolve();
            });

            // Capture Canvas Stream
            const canvasStream = exportCanvas.captureStream(30);

            // Capture Audio Stream if available
            try {
                const audioContext = new (window.AudioContext || window.webkitAudioContext)();
                const source = audioContext.createMediaElementSource(liveVideoPlayer);
                const dest = audioContext.createMediaStreamDestination();
                source.connect(dest);
                source.connect(audioContext.destination);
                dest.stream.getAudioTracks().forEach(track => canvasStream.addTrack(track));
            } catch (e) {
                console.log("Audio capture note:", e);
            }

            // Determine supported mime type
            let mimeType = 'video/webm;codecs=vp9,opus';
            if (!MediaRecorder.isTypeSupported(mimeType)) {
                mimeType = 'video/webm';
                if (!MediaRecorder.isTypeSupported(mimeType)) {
                    mimeType = 'video/mp4';
                }
            }

            const recorder = new MediaRecorder(canvasStream, {
                mimeType: MediaRecorder.isTypeSupported(mimeType) ? mimeType : undefined,
                videoBitsPerSecond: 4000000 // 4 Mbps high fidelity
            });

            const recordedChunks = [];
            recorder.ondataavailable = (e) => {
                if (e.data.size > 0) recordedChunks.push(e.data);
            };

            const recordingPromise = new Promise((resolve) => {
                recorder.onstop = () => resolve();
            });

            recorder.start(200);
            await liveVideoPlayer.play();

            // Frame Render Loop
            let animationFrameId;
            const renderFrame = () => {
                if (!isRecording) return;

                const currTime = liveVideoPlayer.currentTime;
                if (currTime >= end || liveVideoPlayer.ended) {
                    // Completed!
                    cancelAnimationFrame(animationFrameId);
                    liveVideoPlayer.pause();
                    recorder.stop();
                    return;
                }

                // Progress update
                const percent = Math.min(95, Math.floor(((currTime - start) / duration) * 90) + 5);
                updateProgress(percent, `Rendering frame at ${currTime.toFixed(1)}s / ${end.toFixed(1)}s`);

                // Apply Color Filter
                if (filterType === 'vibrant') {
                    ctx.filter = 'saturate(1.4) contrast(1.1)';
                } else if (filterType === 'warm') {
                    ctx.filter = 'sepia(0.2) saturate(1.2)';
                } else if (filterType === 'noir') {
                    ctx.filter = 'grayscale(1) contrast(1.2)';
                } else {
                    ctx.filter = 'none';
                }

                // Draw Video Frame according to Shorts Style
                if (selectedAspect === '9:16') {
                    if (selectedShortStyle === 'blur') {
                        // Blurred Background
                        ctx.save();
                        ctx.filter = 'blur(25px) brightness(0.6)';
                        ctx.drawImage(liveVideoPlayer, 0, 0, targetWidth, targetHeight);
                        ctx.restore();

                        // Centered Sharp Video
                        const vAspect = liveVideoPlayer.videoWidth / liveVideoPlayer.videoHeight;
                        const fgHeight = targetWidth / vAspect;
                        const fgY = (targetHeight - fgHeight) / 2;
                        ctx.drawImage(liveVideoPlayer, 0, fgY, targetWidth, fgHeight);

                    } else {
                        // Center Crop: Calculate source cropping based on draggable cropLeftPercent
                        const sourceWidth = liveVideoPlayer.videoHeight * (9 / 16);
                        const sourceHeight = liveVideoPlayer.videoHeight;
                        const maxSourceX = liveVideoPlayer.videoWidth - sourceWidth;
                        const sourceX = (cropLeftPercent / 43.75) * maxSourceX;

                        ctx.drawImage(
                            liveVideoPlayer,
                            Math.max(0, sourceX), 0, sourceWidth, sourceHeight,
                            0, 0, targetWidth, targetHeight
                        );
                    }
                } else {
                    // Standard fit
                    ctx.drawImage(liveVideoPlayer, 0, 0, targetWidth, targetHeight);
                }

                // Draw AI Subtitles if enabled
                if (addCaptions && subtitleCues.length > 0) {
                    const activeCue = subtitleCues.find(c => currTime >= c.start && currTime <= c.end);
                    if (activeCue && activeCue.text) {
                        drawSubtitleText(ctx, activeCue.text, targetWidth, targetHeight, selectedCaptionStyle, selectedCaptionPos);
                    }
                }

                animationFrameId = requestAnimationFrame(renderFrame);
            };

            renderFrame();
            await recordingPromise;

            // Generate Download File
            updateProgress(98, "Finalizing video blob...");
            const blob = new Blob(recordedChunks, { type: mimeType });
            const blobUrl = URL.createObjectURL(blob);
            const fileName = `Short_${(currentVideoData?.title || 'video').replace(/[^a-zA-Z0-9]/g, '_').substring(0, 30)}.mp4`;

            // Auto-trigger Download
            const dlLink = document.createElement('a');
            dlLink.href = blobUrl;
            dlLink.download = fileName;
            document.body.appendChild(dlLink);
            dlLink.click();
            document.body.removeChild(dlLink);

            // Add to Local History
            saveToHistory({
                id: currentVideoData?.id,
                title: currentVideoData?.title || 'Short Video',
                type: '9:16 Short',
                thumbnail: currentVideoData?.thumbnail,
                downloadUrl: blobUrl,
                timestamp: Date.now()
            });

            updateProgress(100, "Download started successfully!");
            setTimeout(() => {
                hideProgressModal();
                isRecording = false;
            }, 1200);

        } catch (err) {
            console.error(err);
            alert('In-browser export encountered an error: ' + err.message);
            hideProgressModal();
            isRecording = false;
        }
    });

    // Helper: Draw Subtitle on Canvas
    function drawSubtitleText(ctx, text, canvasWidth, canvasHeight, style, position) {
        ctx.save();
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';

        let posY = canvasHeight * 0.85; // Bottom
        if (position === 'top') posY = canvasHeight * 0.15;
        if (position === 'middle') posY = canvasHeight * 0.5;

        const posX = canvasWidth / 2;
        const fontSize = Math.floor(canvasWidth * 0.052);

        if (style === 'hormozi') {
            // Bold Yellow, Uppercase, Heavy Black Border
            ctx.font = `900 ${fontSize}px "Arial Black", Impact, sans-serif`;
            ctx.fillStyle = '#FFFF00';
            ctx.strokeStyle = '#000000';
            ctx.lineWidth = Math.max(4, fontSize * 0.18);
            ctx.strokeText(text.toUpperCase(), posX, posY);
            ctx.fillText(text.toUpperCase(), posX, posY);

        } else if (style === 'neon') {
            // Glowing Cyan Text
            ctx.font = `800 ${fontSize}px "Inter", sans-serif`;
            ctx.shadowColor = '#00ffff';
            ctx.shadowBlur = 15;
            ctx.fillStyle = '#00ffff';
            ctx.fillText(text, posX, posY);

        } else {
            // Modern Minimal: Dark pill backdrop + Clean White Text
            ctx.font = `600 ${fontSize * 0.9}px "Inter", sans-serif`;
            const textMetrics = ctx.measureText(text);
            const padX = 16;
            const padY = 8;
            ctx.fillStyle = 'rgba(0, 0, 0, 0.75)';
            ctx.beginPath();
            ctx.roundRect(
                posX - textMetrics.width / 2 - padX,
                posY - fontSize / 2 - padY,
                textMetrics.width + padX * 2,
                fontSize + padY * 2,
                8
            );
            ctx.fill();

            ctx.fillStyle = '#ffffff';
            ctx.fillText(text, posX, posY);
        }

        ctx.restore();
    }

    // =========================================================================
    // SERVER-SIDE HD RENDER WORKER (FFMPEG FALLBACK)
    // =========================================================================
    async function startServerDownload(type) {
        if (!youtubeUrlInput.value) return;

        showProgressModal("Initializing Server Task...", "Sending configuration to backend worker");

        const payload = {
            url: youtubeUrlInput.value.trim(),
            type: type,
            quality: selectedQuality,
            trim_start: parseFloat(startTimeSlider.value) || 0,
            trim_duration: parseFloat(durationSlider.value) || 30,
            short_style: selectedShortStyle,
            add_captions: type === 'short' ? shortsCaptionsCard.classList.contains('checked') : videoCaptionsCard.classList.contains('checked'),
            caption_style: selectedCaptionStyle
        };

        try {
            const res = await fetch('/api/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await res.json();
            if (!res.ok || data.error) throw new Error(data.error || 'Server rejected download task');

            // Listen to SSE progress
            const taskId = data.task_id;
            const eventSource = new EventSource(`/api/progress/${taskId}`);

            eventSource.onmessage = (event) => {
                const status = JSON.parse(event.data);
                updateProgress(status.percent || 0, status.status || 'Processing...');

                if (status.step === 'done' && status.file) {
                    eventSource.close();
                    updateProgress(100, "Download Complete!");

                    // Trigger direct file download
                    const dl = document.createElement('a');
                    dl.href = status.file;
                    dl.download = '';
                    document.body.appendChild(dl);
                    dl.click();
                    document.body.removeChild(dl);

                    // Save to local history
                    saveToHistory({
                        id: currentVideoData?.id,
                        title: currentVideoData?.title || 'Downloaded Media',
                        type: type === 'short' ? 'Short HD' : type.toUpperCase(),
                        thumbnail: currentVideoData?.thumbnail,
                        downloadUrl: status.file,
                        timestamp: Date.now()
                    });

                    setTimeout(() => hideProgressModal(), 1500);
                } else if (status.step === 'error') {
                    eventSource.close();
                    alert('Server error: ' + (status.error || 'Rendering failed.'));
                    hideProgressModal();
                }
            };

            eventSource.onerror = () => {
                eventSource.close();
                alert('Connection to server progress stream lost.');
                hideProgressModal();
            };

        } catch (err) {
            alert('Download request failed: ' + err.message);
            hideProgressModal();
        }
    }

    processBtn.addEventListener('click', () => startServerDownload('short'));
    videoDownloadBtn.addEventListener('click', () => startServerDownload('video'));
    mp3DownloadBtn.addEventListener('click', () => startServerDownload('mp3'));

    // --- PROGRESS MODAL UTILITIES ---
    function showProgressModal(title, detail) {
        progressStatus.textContent = title;
        progressDetail.textContent = detail;
        progressbarFill.style.width = '0%';
        progressPercent.textContent = '0%';
        progressModal.classList.add('active');
        progressModal.setAttribute('aria-hidden', 'false');
    }

    function updateProgress(percent, detail) {
        progressbarFill.style.width = `${percent}%`;
        progressPercent.textContent = `${percent}%`;
        if (detail) progressDetail.textContent = detail;
    }

    function hideProgressModal() {
        progressModal.classList.remove('active');
        progressModal.setAttribute('aria-hidden', 'true');
    }

    cancelProgressBtn.addEventListener('click', () => {
        hideProgressModal();
        isRecording = false;
        liveVideoPlayer.pause();
    });

    // =========================================================================
    // LOCAL DOWNLOADS HISTORY GALLERY
    // =========================================================================
    function loadHistory() {
        const history = JSON.parse(localStorage.getItem('creatorstudio_history') || '[]');
        galleryGrid.innerHTML = '';

        if (history.length === 0) {
            galleryGrid.innerHTML = `
                <div class="gallery-empty">
                    <i data-lucide="clapperboard" class="empty-icon"></i>
                    <p>No downloads yet. Paste any YouTube video above to start creating!</p>
                </div>
            `;
            if (typeof lucide !== 'undefined') lucide.createIcons();
            return;
        }

        history.forEach((item, idx) => {
            const card = document.createElement('div');
            card.className = 'history-card';
            card.innerHTML = `
                <div class="history-thumb-wrap">
                    <img src="${item.thumbnail || '/static/pwa_icons/icon-192.png'}" alt="${item.title}" loading="lazy">
                    <span class="history-type-badge">${item.type}</span>
                </div>
                <div class="history-info">
                    <div class="history-title" title="${item.title}">${item.title}</div>
                    <div class="history-actions">
                        <a href="${item.downloadUrl}" download class="btn-history-dl">
                            <i data-lucide="download"></i> Download
                        </a>
                        <button type="button" class="btn-clear-history" data-idx="${idx}" title="Remove entry">
                            <i data-lucide="x"></i>
                        </button>
                    </div>
                </div>
            `;
            galleryGrid.appendChild(card);
        });

        galleryGrid.querySelectorAll('.btn-clear-history').forEach(btn => {
            btn.addEventListener('click', () => {
                const idx = parseInt(btn.dataset.idx);
                history.splice(idx, 1);
                localStorage.setItem('creatorstudio_history', JSON.stringify(history));
                loadHistory();
            });
        });

        if (typeof lucide !== 'undefined') lucide.createIcons();
    }

    function saveToHistory(item) {
        const history = JSON.parse(localStorage.getItem('creatorstudio_history') || '[]');
        history.unshift(item);
        if (history.length > 20) history.pop();
        localStorage.setItem('creatorstudio_history', JSON.stringify(history));
        loadHistory();
    }

    if (clearHistoryBtn) {
        clearHistoryBtn.addEventListener('click', () => {
            if (confirm('Clear your download history?')) {
                localStorage.removeItem('creatorstudio_history');
                loadHistory();
            }
        });
    }

    loadHistory();

    // =========================================================================
    // PROGRESSIVE WEB APP (PWA) INSTALL LOGIC
    // =========================================================================
    window.addEventListener('beforeinstallprompt', (e) => {
        e.preventDefault();
        deferredPrompt = e;
        if (pwaInstallBtn) {
            pwaInstallBtn.style.display = 'flex';
        }
    });

    if (pwaInstallBtn) {
        pwaInstallBtn.addEventListener('click', async () => {
            if (deferredPrompt) {
                deferredPrompt.prompt();
                const { outcome } = await deferredPrompt.userChoice;
                if (outcome === 'accepted') {
                    pwaInstallBtn.style.display = 'none';
                }
                deferredPrompt = null;
            }
        });
    }

    window.addEventListener('appinstalled', () => {
        if (pwaInstallBtn) pwaInstallBtn.style.display = 'none';
    });
});
