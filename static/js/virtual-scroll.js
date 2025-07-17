/* Virtual Scrolling and Performance Optimizations for Anime Lists */

class VirtualScrollManager {
    constructor(container, itemHeight = 200, visibleBuffer = 5) {
        this.container = container;
        this.itemHeight = itemHeight;
        this.visibleBuffer = visibleBuffer;
        this.items = [];
        this.visibleItems = [];
        this.scrollTop = 0;
        this.containerHeight = 0;
        this.totalHeight = 0;
        
        this.viewport = null;
        this.spacerTop = null;
        this.spacerBottom = null;
        
        this.init();
    }
    
    init() {
        // Create virtual scroll structure
        this.container.innerHTML = `
            <div class="virtual-scroll-spacer-top"></div>
            <div class="virtual-scroll-viewport"></div>
            <div class="virtual-scroll-spacer-bottom"></div>
        `;
        
        this.viewport = this.container.querySelector('.virtual-scroll-viewport');
        this.spacerTop = this.container.querySelector('.virtual-scroll-spacer-top');
        this.spacerBottom = this.container.querySelector('.virtual-scroll-spacer-bottom');
        
        // Set up scroll listener
        this.container.addEventListener('scroll', this.handleScroll.bind(this));
        
        // Set up resize observer
        if (window.ResizeObserver) {
            this.resizeObserver = new ResizeObserver(this.handleResize.bind(this));
            this.resizeObserver.observe(this.container);
        }
        
        this.updateContainerHeight();
    }
    
    setItems(items) {
        this.items = items;
        this.totalHeight = items.length * this.itemHeight;
        this.updateView();
    }
    
    handleScroll() {
        this.scrollTop = this.container.scrollTop;
        this.updateView();
    }
    
    handleResize() {
        this.updateContainerHeight();
        this.updateView();
    }
    
    updateContainerHeight() {
        this.containerHeight = this.container.clientHeight;
    }
    
    updateView() {
        const startIndex = Math.floor(this.scrollTop / this.itemHeight);
        const endIndex = Math.min(
            startIndex + Math.ceil(this.containerHeight / this.itemHeight) + this.visibleBuffer,
            this.items.length
        );
        
        const visibleStartIndex = Math.max(0, startIndex - this.visibleBuffer);
        const visibleEndIndex = Math.min(endIndex + this.visibleBuffer, this.items.length);
        
        // Update spacers
        this.spacerTop.style.height = `${visibleStartIndex * this.itemHeight}px`;
        this.spacerBottom.style.height = `${(this.items.length - visibleEndIndex) * this.itemHeight}px`;
        
        // Render visible items
        this.renderVisibleItems(visibleStartIndex, visibleEndIndex);
    }
    
    renderVisibleItems(startIndex, endIndex) {
        const fragment = document.createDocumentFragment();
        
        for (let i = startIndex; i < endIndex; i++) {
            const item = this.items[i];
            const itemElement = this.createItemElement(item, i);
            fragment.appendChild(itemElement);
        }
        
        this.viewport.innerHTML = '';
        this.viewport.appendChild(fragment);
    }
    
    createItemElement(anime, index) {
        const itemDiv = document.createElement('div');
        itemDiv.className = 'anime-card virtual-scroll-item';
        itemDiv.style.height = `${this.itemHeight}px`;
        itemDiv.setAttribute('data-index', index);
        
        // Create optimized anime card HTML
        itemDiv.innerHTML = this.createAnimeCardHTML(anime);
        
        return itemDiv;
    }
    
    createAnimeCardHTML(anime) {
        const status = anime.list_status?.status || 'unknown';
        const score = anime.list_status?.score || 0;
        const episodes = anime.list_status?.num_episodes_watched || 0;
        const totalEpisodes = anime.node?.num_episodes || '?';
        const title = anime.node?.title || 'Unknown Title';
        const imageUrl = anime.node?.main_picture?.medium || '/static/placeholder.png';
        
        // Calculate progress
        const progress = totalEpisodes > 0 ? (episodes / totalEpisodes * 100) : 0;
        
        return `
            <div class="card h-100 anime-card-optimized" onclick="showAnimeDetails(${anime.node?.id})">
                <div class="anime-image-container">
                    <img src="${imageUrl}" 
                         alt="${title}" 
                         class="anime-image lazy-load"
                         loading="lazy"
                         onerror="this.src='/static/placeholder.png'">
                    <div class="anime-overlay">
                        <div class="anime-score ${score > 0 ? 'has-score' : ''}">
                            ${score > 0 ? '★ ' + score : ''}
                        </div>
                    </div>
                </div>
                <div class="card-body p-2">
                    <h6 class="card-title anime-title">${title}</h6>
                    <div class="anime-progress">
                        <div class="progress progress-sm mb-1">
                            <div class="progress-bar bg-primary" style="width: ${progress}%"></div>
                        </div>
                        <small class="text-muted">${episodes}/${totalEpisodes} episodes</small>
                    </div>
                    <div class="anime-status status-${status}">
                        ${this.getStatusDisplay(status)}
                    </div>
                </div>
            </div>
        `;
    }
    
    getStatusDisplay(status) {
        const statusMap = {
            'watching': '<i class="fas fa-play text-success"></i> Watching',
            'completed': '<i class="fas fa-check text-primary"></i> Completed',
            'plan_to_watch': '<i class="fas fa-clock text-warning"></i> Plan to Watch',
            'on_hold': '<i class="fas fa-pause text-info"></i> On Hold',
            'dropped': '<i class="fas fa-times text-danger"></i> Dropped'
        };
        
        return statusMap[status] || '<i class="fas fa-question text-muted"></i> Unknown';
    }
}

class LazyImageLoader {
    constructor() {
        this.imageObserver = null;
        this.init();
    }
    
    init() {
        if ('IntersectionObserver' in window) {
            this.imageObserver = new IntersectionObserver(this.handleIntersection.bind(this), {
                rootMargin: '50px 0px',
                threshold: 0.01
            });
            
            // Observe existing lazy images
            this.observeImages();
        } else {
            // Fallback for older browsers
            this.loadAllImages();
        }
    }
    
    observeImages() {
        const lazyImages = document.querySelectorAll('img.lazy-load');
        lazyImages.forEach(img => this.imageObserver.observe(img));
    }
    
    handleIntersection(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                this.loadImage(img);
                this.imageObserver.unobserve(img);
            }
        });
    }
    
    loadImage(img) {
        if (img.dataset.src) {
            img.src = img.dataset.src;
            img.classList.remove('lazy-load');
        }
    }
    
    loadAllImages() {
        const lazyImages = document.querySelectorAll('img.lazy-load');
        lazyImages.forEach(this.loadImage);
    }
}

class AnimeListOptimizer {
    constructor(containerId, options = {}) {
        this.container = document.getElementById(containerId);
        this.options = {
            enableVirtualScroll: options.enableVirtualScroll !== false,
            itemHeight: options.itemHeight || 200,
            enableLazyLoading: options.enableLazyLoading !== false,
            filterDebounceMs: options.filterDebounceMs || 300,
            ...options
        };
        
        this.virtualScroll = null;
        this.lazyLoader = null;
        this.originalItems = [];
        this.filteredItems = [];
        this.filterTimeout = null;
        
        this.init();
    }
    
    init() {
        if (!this.container) {
            console.warn('Anime list container not found');
            return;
        }
        
        // Initialize lazy loading
        if (this.options.enableLazyLoading) {
            this.lazyLoader = new LazyImageLoader();
        }
        
        // Initialize virtual scrolling for large lists
        if (this.options.enableVirtualScroll && this.shouldUseVirtualScroll()) {
            this.initVirtualScroll();
        }
        
        // Set up filtering
        this.initFiltering();
        
        // Set up performance monitoring
        this.initPerformanceMonitoring();
    }
    
    shouldUseVirtualScroll() {
        const animeCards = this.container.querySelectorAll('.anime-card');
        return animeCards.length > 50; // Use virtual scroll for >50 items
    }
    
    initVirtualScroll() {
        // Extract existing anime data
        this.extractAnimeData();
        
        if (this.originalItems.length > 50) {
            this.virtualScroll = new VirtualScrollManager(
                this.container,
                this.options.itemHeight
            );
            this.virtualScroll.setItems(this.originalItems);
            
            console.log(`🚀 Virtual scrolling enabled for ${this.originalItems.length} items`);
        }
    }
    
    extractAnimeData() {
        const animeCards = this.container.querySelectorAll('.anime-card');
        this.originalItems = Array.from(animeCards).map(card => {
            // Extract anime data from existing cards
            const animeId = card.getAttribute('data-anime-id');
            const titleElement = card.querySelector('.anime-title, .card-title');
            const imageElement = card.querySelector('.anime-image, img');
            
            return {
                node: {
                    id: animeId,
                    title: titleElement?.textContent?.trim(),
                    main_picture: {
                        medium: imageElement?.src || imageElement?.dataset?.src
                    },
                    num_episodes: this.extractTotalEpisodes(card)
                },
                list_status: {
                    status: this.extractStatus(card),
                    score: this.extractScore(card),
                    num_episodes_watched: this.extractWatchedEpisodes(card)
                }
            };
        });
        
        this.filteredItems = [...this.originalItems];
    }
    
    extractStatus(card) {
        const statusClasses = ['watching', 'completed', 'plan_to_watch', 'on_hold', 'dropped'];
        for (const status of statusClasses) {
            if (card.classList.contains(status) || card.querySelector(`.status-${status}`)) {
                return status;
            }
        }
        return 'unknown';
    }
    
    extractScore(card) {
        const scoreElement = card.querySelector('.anime-score, .score');
        if (scoreElement) {
            const scoreText = scoreElement.textContent.replace(/[^\d.]/g, '');
            return parseFloat(scoreText) || 0;
        }
        return 0;
    }
    
    extractWatchedEpisodes(card) {
        const progressElement = card.querySelector('.anime-progress, .progress-text');
        if (progressElement) {
            const match = progressElement.textContent.match(/(\d+)\/\d+/);
            return match ? parseInt(match[1]) : 0;
        }
        return 0;
    }
    
    extractTotalEpisodes(card) {
        const progressElement = card.querySelector('.anime-progress, .progress-text');
        if (progressElement) {
            const match = progressElement.textContent.match(/\d+\/(\d+)/);
            return match ? parseInt(match[1]) : 0;
        }
        return 0;
    }
    
    initFiltering() {
        const filterInput = document.getElementById('animeFilter');
        if (filterInput) {
            filterInput.addEventListener('input', this.handleFilterInput.bind(this));
        }
    }
    
    handleFilterInput(event) {
        const query = event.target.value.toLowerCase().trim();
        
        // Debounce filtering
        clearTimeout(this.filterTimeout);
        this.filterTimeout = setTimeout(() => {
            this.filterItems(query);
        }, this.options.filterDebounceMs);
    }
    
    filterItems(query) {
        if (!query) {
            this.filteredItems = [...this.originalItems];
        } else {
            this.filteredItems = this.originalItems.filter(anime => {
                const title = anime.node?.title?.toLowerCase() || '';
                return title.includes(query);
            });
        }
        
        // Update display
        if (this.virtualScroll) {
            this.virtualScroll.setItems(this.filteredItems);
        } else {
            this.updateTraditionalDisplay();
        }
        
        // Update results count
        this.updateResultsCount();
    }
    
    updateTraditionalDisplay() {
        const animeCards = this.container.querySelectorAll('.anime-card');
        let visibleCount = 0;
        
        animeCards.forEach((card, index) => {
            if (index < this.filteredItems.length) {
                card.style.display = '';
                visibleCount++;
            } else {
                card.style.display = 'none';
            }
        });
    }
    
    updateResultsCount() {
        const countElement = document.querySelector('.results-count, .anime-count');
        if (countElement) {
            const total = this.originalItems.length;
            const filtered = this.filteredItems.length;
            
            if (filtered === total) {
                countElement.textContent = `${total} entries`;
            } else {
                countElement.textContent = `${filtered} of ${total} entries`;
            }
        }
    }
    
    initPerformanceMonitoring() {
        // Monitor scroll performance
        let scrollTimeout;
        this.container.addEventListener('scroll', () => {
            clearTimeout(scrollTimeout);
            scrollTimeout = setTimeout(() => {
                this.measureScrollPerformance();
            }, 100);
        });
    }
    
    measureScrollPerformance() {
        const start = performance.now();
        
        // Trigger any pending renders
        requestAnimationFrame(() => {
            const end = performance.now();
            const scrollTime = end - start;
            
            if (scrollTime > 16) { // >16ms indicates potential frame drops
                console.warn(`Slow scroll detected: ${scrollTime.toFixed(2)}ms`);
            }
        });
    }
}

// Auto-initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Initialize for anime list pages
    if (document.getElementById('animeListContainer')) {
        new AnimeListOptimizer('animeListContainer');
    }
    
    // Initialize for search results
    if (document.getElementById('searchResults')) {
        new AnimeListOptimizer('searchResults', {
            itemHeight: 150, // Smaller height for search results
            filterDebounceMs: 150 // Faster filtering for search
        });
    }
});

// Export for global use
window.VirtualScrollManager = VirtualScrollManager;
window.LazyImageLoader = LazyImageLoader;
window.AnimeListOptimizer = AnimeListOptimizer;
