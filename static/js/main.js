document.addEventListener('DOMContentLoaded', () => {
    // Current video state
    let loadedVideoDuration = 0;
    let loadedVideoTitle = '';
    
    // UI Elements
    const searchForm = document.getElementById('search-form');
    const youtubeUrlInput = document.getElementById('youtube-url');
    const searchBtn = document.getElementById('search-btn');
    const workspacePanel = document.getElementById('workspace-panel');
    
    // Metadata Preview Elements
    const videoThumbnail = document.getElementById('video-thumbnail');
    const videoDuration = document.getElementById('video-duration');
    const videoTitle = document.getElementById('video-title');
    const videoAuthor = document.getElementById('video-author');
    const videoDesc = document.getElementById('video-desc');
    
    // Config Tabs
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabContents = document.querySelectorAll('.tab-content');
    
    // Quality selection
    const qualityOptions = document.querySelectorAll('.quality-option');
    let selectedQuality = 'best';
    
    qualityOptions.forEach(opt => {
        opt.addEventListener('click', () => {
            qualityOptions.forEach(o => o.classList.remove('selected'));
            opt.classList.add('selected');
            selectedQuality = opt.dataset.quality;
        });
    });
    
    // Checkbox cards (Captions)
    const videoCaptionsCard = document.getElementById('video-captions-card');
    const shortsCaptionsCard = document.getElementById('shorts-captions-card');
    
    [videoCaptionsCard, shortsCaptionsCard].forEach(card => {
        card.addEventListener('click', () => {
            card.classList.toggle('checked');
        });
    });
    
    // Shorts Style selection
    const shortsStyleCards = document.querySelectorAll('.shorts-style-card');
    let selectedShortStyle = 'crop';
    
    shortsStyleCards.forEach(card => {
        card.addEventListener('click', () => {
            shortsStyleCards.forEach(c => c.classList.remove('selected'));
            card.classList.add('selected');
            selectedShortStyle = card.dataset.style;
        });
    });
    
    // Sliders & Range controls
    const startTimeSlider = document.getElementById('shorts-start-time');
    const durationSlider = document.getElementById('shorts-duration');
    const startTimeVal = document.getElementById('start-time-val');
    const durationVal = document.getElementById('duration-val');
    
    startTimeSlider.addEventListener('input', () => {
        const val = parseInt(startTimeSlider.value);
        startTimeVal.textContent = `${val}s`;
        
        // Ensure start + duration doesn't exceed total video duration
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
        const val = parseInt(durationSlider.value);
        durationVal.textContent = `${val}s`;
    });
    
    // Tab switching
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            btn.classList.add('active');
            document.getElementById(btn.dataset.tab).classList.add('active');
        });
    });
    
    // Fetch Video Metadata
    searchForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const url = youtubeUrlInput.value.trim();
        if (!url) return;
        
        // Set loading state
        searchBtn.disabled = true;
        const origBtnHtml = searchBtn.innerHTML;
        searchBtn.innerHTML = `<span class="spinner-ring" style="width: 18px; height: 18px; display: inline-block; border-width: 2px;"></span> <span>Fetching...</span>`;
        
        try {
            const response = await fetch('/api/metadata', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url })
            });
            const data = await response.json();
            
            if (data.error) {
                alert(`Error loading metadata: ${data.error}`);
                workspacePanel.style.display = 'none';
            } else {
                // Populate metadata
                videoThumbnail.src = data.thumbnail;
                videoDuration.textContent = data.duration_str;
                videoTitle.textContent = data.title;
                videoAuthor.textContent = data.uploader;
                videoDesc.textContent = data.description || 'No description available.';
                
                loadedVideoDuration = data.duration;
                loadedVideoTitle = data.title;
                
                // Configure range slider maximums
                startTimeSlider.max = Math.max(0, loadedVideoDuration - 5);
                startTimeSlider.value = 0;
                startTimeVal.textContent = '0s';
                
                durationSlider.max = Math.min(60, loadedVideoDuration);
                durationSlider.value = Math.min(30, loadedVideoDuration);
                durationVal.textContent = `${durationSlider.value}s`;
                
                // Show workspace
                workspacePanel.style.display = 'grid';
                workspacePanel.scrollIntoView({ behavior: 'smooth' });
            }
        } catch (err) {
            console.error(err);
            alert('An unexpected network error occurred while fetching video details.');
            workspacePanel.style.display = 'none';
        } finally {
            searchBtn.disabled = false;
            searchBtn.innerHTML = origBtnHtml;
            lucide.createIcons();
        }
    });
    
    // Progress modal control
    const progressModal = document.getElementById('progress-modal');
    const progressStatus = document.getElementById('progress-status');
    const progressDetail = document.getElementById('progress-detail');
    const progressbarFill = document.getElementById('progressbar-fill');
    const progressPercent = document.getElementById('progress-percent');
    
    // Process Submission
    const processBtn = document.getElementById('process-btn');
    processBtn.addEventListener('click', async () => {
        const url = youtubeUrlInput.value.trim();
        const activeTabBtn = document.querySelector('.tab-btn.active');
        const activeTabId = activeTabBtn.dataset.tab;
        
        let type = 'video';
        let addCaptions = false;
        
        if (activeTabId === 'mp3-tab') {
            type = 'mp3';
        } else if (activeTabId === 'shorts-tab') {
            type = 'short';
            addCaptions = shortsCaptionsCard.classList.contains('checked');
        } else {
            type = 'video';
            addCaptions = videoCaptionsCard.classList.contains('checked');
        }
        
        const payload = {
            url,
            type,
            quality: selectedQuality,
            trim_start: startTimeSlider.value,
            trim_duration: durationSlider.value,
            short_style: selectedShortStyle,
            add_captions: addCaptions
        };
        
        // Disable button & open progress modal
        processBtn.disabled = true;
        progressStatus.textContent = "Connecting...";
        progressDetail.textContent = "Starting process on server...";
        progressbarFill.style.width = '0%';
        progressPercent.textContent = '0%';
        progressModal.style.display = 'flex';
        
        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await response.json();
            
            if (data.error) {
                alert(`Error starting processing task: ${data.error}`);
                progressModal.style.display = 'none';
                processBtn.disabled = false;
            } else {
                // Task started, listen to SSE stream
                const taskId = data.task_id;
                trackProgress(taskId, type);
            }
        } catch (err) {
            console.error(err);
            alert('A network error occurred while submitting the download request.');
            progressModal.style.display = 'none';
            processBtn.disabled = false;
        }
    });
    
    function trackProgress(taskId, downloadType) {
        const eventSource = new EventSource(`/api/progress/${taskId}`);
        
        eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.error) {
                eventSource.close();
                alert(`Processing failed: ${data.error}`);
                progressModal.style.display = 'none';
                processBtn.disabled = false;
                return;
            }
            
            // Update modal UI
            progressStatus.textContent = data.status || 'Processing...';
            progressDetail.textContent = `Current step: ${data.step}`;
            progressbarFill.style.width = `${data.percent}%`;
            progressPercent.textContent = `${data.percent}%`;
            
            if (data.step === 'done') {
                eventSource.close();
                progressModal.style.display = 'none';
                processBtn.disabled = false;
                
                // Add downloaded item to gallery
                addToGallery({
                    title: loadedVideoTitle,
                    type: downloadType,
                    file: data.file,
                    timestamp: new Date().toLocaleTimeString()
                });
            }
        };
        
        eventSource.onerror = (err) => {
            console.error("EventSource Error:", err);
            eventSource.close();
            alert("Lost connection to processing server. Checking task status...");
            progressModal.style.display = 'none';
            processBtn.disabled = false;
        };
    }
    
    // Gallery Manager
    const galleryGrid = document.getElementById('gallery-grid');
    const galleryEmpty = document.getElementById('gallery-empty');
    
    function addToGallery(item) {
        // Hide empty placeholder
        if (galleryEmpty) {
            galleryEmpty.style.display = 'none';
        }
        
        const card = document.createElement('div');
        card.className = 'gallery-card';
        
        // Media Preview layout based on file type
        let mediaHtml = '';
        let ratioClass = '';
        
        if (item.type === 'mp3') {
            mediaHtml = `
                <div class="gallery-audio-icon">
                    <i data-lucide="music-4" style="width: 50px; height: 50px;"></i>
                </div>
                <audio controls src="${item.file}" style="position: absolute; bottom: 10px; left: 10px; right: 10px; width: calc(100% - 20px);"></audio>
            `;
        } else {
            ratioClass = item.type === 'short' ? 'short-ratio' : '';
            mediaHtml = `
                <video class="gallery-video-player" controls preload="metadata">
                    <source src="${item.file}" type="video/mp4">
                    Your browser does not support the video tag.
                </video>
            `;
        }
        
        let typeLabel = 'Video';
        let badgeClass = 'video-badge';
        if (item.type === 'mp3') {
            typeLabel = 'MP3';
            badgeClass = 'audio-badge';
        } else if (item.type === 'short') {
            typeLabel = 'Short';
            badgeClass = 'short-badge';
        }
        
        card.innerHTML = `
            <div class="gallery-media-preview ${ratioClass}">
                ${mediaHtml}
            </div>
            <div class="gallery-body">
                <div class="gallery-card-title" title="${item.title}">${item.title}</div>
                <div class="gallery-card-meta">
                    <span class="gallery-type-badge ${badgeClass}">${typeLabel}</span>
                    <span>${item.timestamp}</span>
                </div>
                <a href="${item.file}" class="gallery-download-btn" download="${item.title}.${item.type === 'mp3' ? 'mp3' : 'mp4'}">
                    <i data-lucide="download" style="width: 16px; height: 16px;"></i>
                    Download File
                </a>
            </div>
        `;
        
        // Prepend card to show latest downloads first
        galleryGrid.insertBefore(card, galleryGrid.firstChild);
        
        // Re-initialize Lucide Icons
        lucide.createIcons();
        
        // Smooth scroll to gallery
        galleryGrid.scrollIntoView({ behavior: 'smooth' });
    }
});
