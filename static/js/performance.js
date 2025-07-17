/**
 * Frontend Performance Optimizations for MyAnimeList Dashboard
 * Handles lazy loading, debounced search, and performance monitoring
 */

class AnimeListOptimizer {
    constructor() {
        this.searchDebounceTimer = null;
        this.searchDebounceDelay = 500; // 500ms delay
        this.lazyLoadObserver = null;
        this.performanceMetrics = {
            loadTimes: [],
            searchQueries: 0,
            cacheHits: 0
        };
        
        this.init();
    }
    
    init() {
        this.setupLazyLoading();
        this.setupSearch();
        this.setupPerformanceMonitoring();
        this.setupCacheManagement();
    }
    
    /**
     * Setup lazy loading for images and content
     */
    setupLazyLoading() {
        // Intersection Observer for lazy loading images
        if ('IntersectionObserver' in window) {
            this.lazyLoadObserver = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        
                        // Load the actual image
                        if (img.dataset.src) {
                            img.src = img.dataset.src;
                            img.classList.remove('lazy');
                            img.classList.add('loaded');
                            
                            // Stop observing this image
                            this.lazyLoadObserver.unobserve(img);
                        }
                        
                        // Load additional data if needed
                        if (img.dataset.animeId && !img.dataset.loaded) {
                            this.loadAnimeDetails(img.dataset.animeId);
                            img.dataset.loaded = 'true';
                        }
                    }
                });
            }, {
                rootMargin: '50px' // Start loading 50px before entering viewport
            });
            
            // Observe all lazy images
            this.observeLazyImages();
        }
        
        // Fallback for browsers without Intersection Observer
        else {
            this.fallbackLazyLoading();
        }
    }
    
    observeLazyImages() {
        const lazyImages = document.querySelectorAll('img.lazy');
        lazyImages.forEach(img => {
            this.lazyLoadObserver.observe(img);
        });
    }
    
    fallbackLazyLoading() {
        const lazyImages = document.querySelectorAll('img.lazy');
        
        const loadImagesInViewport = () => {
            lazyImages.forEach(img => {
                if (this.isInViewport(img) && img.dataset.src) {
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    img.classList.add('loaded');
                }
            });
        };
        
        // Check on scroll and resize
        window.addEventListener('scroll', this.throttle(loadImagesInViewport, 100));
        window.addEventListener('resize', this.throttle(loadImagesInViewport, 100));
        
        // Initial check
        loadImagesInViewport();
    }
    
    isInViewport(element) {
        const rect = element.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
            rect.right <= (window.innerWidth || document.documentElement.clientWidth)
        );
    }
    
    /**
     * Setup debounced search functionality
     */
    setupSearch() {
        const searchInput = document.querySelector('#search-input, input[name="q"]');
        if (searchInput) {
            // Remove any existing event listeners
            searchInput.removeEventListener('input', this.handleSearchInput);
            
            // Add debounced search
            searchInput.addEventListener('input', (e) => this.handleSearchInput(e));
            
            // Add search suggestions if container exists
            this.setupSearchSuggestions(searchInput);
        }
    }
    
    handleSearchInput(event) {
        const query = event.target.value.trim();
        
        // Clear existing timer
        if (this.searchDebounceTimer) {
            clearTimeout(this.searchDebounceTimer);
        }
        
        // Set new timer
        this.searchDebounceTimer = setTimeout(() => {
            if (query.length >= 2) {
                this.performSearch(query);
            } else if (query.length === 0) {
                this.clearSearchResults();
            }
        }, this.searchDebounceDelay);
    }
    
    async performSearch(query) {
        this.performanceMetrics.searchQueries++;
        
        try {
            const startTime = performance.now();
            
            // Check if we have cached results
            const cachedResults = this.getCachedSearchResults(query);
            if (cachedResults) {
                this.displaySearchResults(cachedResults);
                this.performanceMetrics.cacheHits++;
                return;
            }
            
            // Show loading indicator
            this.showSearchLoading();
            
            // Perform API search
            const response = await fetch(`/api/search?q=${encodeURIComponent(query)}&limit=20`);
            const data = await response.json();
            
            const endTime = performance.now();
            this.performanceMetrics.loadTimes.push(endTime - startTime);
            
            if (data.error) {
                this.showSearchError(data.error);
            } else {
                // Cache the results
                this.cacheSearchResults(query, data);
                this.displaySearchResults(data);
            }
            
        } catch (error) {
            console.error('Search error:', error);
            this.showSearchError('Search failed. Please try again.');
        } finally {
            this.hideSearchLoading();
        }
    }
    
    setupSearchSuggestions(searchInput) {
        const suggestionsContainer = document.createElement('div');
        suggestionsContainer.className = 'search-suggestions';
        suggestionsContainer.style.display = 'none';
        
        searchInput.parentNode.insertBefore(suggestionsContainer, searchInput.nextSibling);
        
        // Add popular search terms (you can customize these)
        this.popularSearches = [
            'Attack on Titan', 'Demon Slayer', 'One Piece', 'Naruto',
            'Dragon Ball', 'Studio Ghibli', 'Romance', 'Action'
        ];
    }
    
    /**
     * Setup performance monitoring
     */
    setupPerformanceMonitoring() {
        // Monitor page load time
        window.addEventListener('load', () => {
            const loadTime = performance.timing.loadEventEnd - performance.timing.navigationStart;
            this.performanceMetrics.loadTimes.push(loadTime);
            
            // Send performance data periodically
            this.startPerformanceReporting();
        });
        
        // Monitor navigation performance
        if ('PerformanceObserver' in window) {
            const observer = new PerformanceObserver((entries) => {
                entries.getEntries().forEach(entry => {
                    if (entry.entryType === 'navigation') {
                        console.log('Navigation performance:', {
                            domContentLoaded: entry.domContentLoadedEventEnd - entry.domContentLoadedEventStart,
                            loadComplete: entry.loadEventEnd - entry.loadEventStart
                        });
                    }
                });
            });
            
            observer.observe({ entryTypes: ['navigation'] });
        }
    }
    
    startPerformanceReporting() {
        // Report performance metrics every 30 seconds
        setInterval(() => {
            this.reportPerformanceMetrics();
        }, 30000);
    }
    
    async reportPerformanceMetrics() {
        if (this.performanceMetrics.loadTimes.length === 0) return;
        
        const avgLoadTime = this.performanceMetrics.loadTimes.reduce((a, b) => a + b, 0) / 
                           this.performanceMetrics.loadTimes.length;
        
        const metrics = {
            avgLoadTime: Math.round(avgLoadTime),
            searchQueries: this.performanceMetrics.searchQueries,
            cacheHits: this.performanceMetrics.cacheHits,
            timestamp: Date.now()
        };
        
        // Log to console (could also send to server)
        console.log('Performance metrics:', metrics);
        
        // Reset metrics
        this.performanceMetrics.loadTimes = [];
        this.performanceMetrics.searchQueries = 0;
        this.performanceMetrics.cacheHits = 0;
    }
    
    /**
     * Setup cache management
     */
    setupCacheManagement() {
        this.searchCache = new Map();
        this.maxCacheSize = 50;
        this.cacheExpiry = 30 * 60 * 1000; // 30 minutes
        
        // Clear expired cache entries periodically
        setInterval(() => {
            this.cleanupCache();
        }, 5 * 60 * 1000); // Every 5 minutes
    }
    
    getCachedSearchResults(query) {
        const cached = this.searchCache.get(query);
        if (cached && Date.now() - cached.timestamp < this.cacheExpiry) {
            return cached.data;
        }
        return null;
    }
    
    cacheSearchResults(query, data) {
        // Remove oldest entries if cache is full
        if (this.searchCache.size >= this.maxCacheSize) {
            const firstKey = this.searchCache.keys().next().value;
            this.searchCache.delete(firstKey);
        }
        
        this.searchCache.set(query, {
            data: data,
            timestamp: Date.now()
        });
    }
    
    cleanupCache() {
        const now = Date.now();
        for (const [key, value] of this.searchCache.entries()) {
            if (now - value.timestamp > this.cacheExpiry) {
                this.searchCache.delete(key);
            }
        }
    }
    
    /**
     * Utility functions
     */
    throttle(func, delay) {
        let timeoutId;
        let lastExecTime = 0;
        
        return function (...args) {
            const currentTime = Date.now();
            
            if (currentTime - lastExecTime > delay) {
                func.apply(this, args);
                lastExecTime = currentTime;
            } else {
                clearTimeout(timeoutId);
                timeoutId = setTimeout(() => {
                    func.apply(this, args);
                    lastExecTime = Date.now();
                }, delay - (currentTime - lastExecTime));
            }
        };
    }
    
    showSearchLoading() {
        const loadingIndicator = document.querySelector('.search-loading');
        if (loadingIndicator) {
            loadingIndicator.style.display = 'block';
        }
    }
    
    hideSearchLoading() {
        const loadingIndicator = document.querySelector('.search-loading');
        if (loadingIndicator) {
            loadingIndicator.style.display = 'none';
        }
    }
    
    showSearchError(message) {
        console.error('Search error:', message);
        // You can implement UI error display here
    }
    
    clearSearchResults() {
        // Clear search results display
        const resultsContainer = document.querySelector('.search-results');
        if (resultsContainer) {
            resultsContainer.innerHTML = '';
        }
    }
    
    displaySearchResults(data) {
        // This would be implemented based on your specific UI
        console.log('Search results:', data);
    }
    
    async loadAnimeDetails(animeId) {
        try {
            const response = await fetch(`/api/anime/${animeId}`);
            const data = await response.json();
            
            if (!data.error) {
                // Update UI with additional details
                this.updateAnimeDisplay(animeId, data);
            }
        } catch (error) {
            console.error('Error loading anime details:', error);
        }
    }
    
    updateAnimeDisplay(animeId, data) {
        // Update the anime display with additional data
        const animeElement = document.querySelector(`[data-anime-id="${animeId}"]`);
        if (animeElement) {
            // Add synopsis, genres, etc.
            console.log('Updating anime display:', animeId, data);
        }
    }
}

// Initialize the optimizer when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.animeOptimizer = new AnimeListOptimizer();
});

// Add performance monitoring for AJAX requests
const originalFetch = window.fetch;
window.fetch = function(...args) {
    const startTime = performance.now();
    
    return originalFetch.apply(this, args).then(response => {
        const endTime = performance.now();
        console.log(`Fetch to ${args[0]} took ${endTime - startTime} milliseconds`);
        return response;
    });
};
