    document.addEventListener('DOMContentLoaded', function () {
        const searchInput = document.getElementById('foodSearch');
        const searchButton = document.getElementById('searchButton');
        const clearFiltersButton = document.getElementById('clearFiltersButton');
        const filterStatus = document.getElementById('filterStatus');
        const bookingSuccessModal = document.getElementById('bookingSuccessModal');
        const closeBookingSuccess = document.getElementById('closeBookingSuccess');
        const cards = Array.from(document.querySelectorAll('.menu-card'));
        const menuPhotos = Array.from(document.querySelectorAll('.menu-photo'));
        const categoryButtons = Array.from(document.querySelectorAll('.cat-btn'));
        const offerButtons = Array.from(document.querySelectorAll('.offer-btn'));
        let activeCategory = 'all';

        function animateCounters() {
            document.querySelectorAll('.stat-number').forEach(counter => {
                const target = parseInt(counter.dataset.target, 10);
                let current = 0;

                const update = () => {
                    current += Math.ceil(target / 50);
                    if (current >= target) {
                        counter.innerText = target.toLocaleString();
                    } else {
                        counter.innerText = current.toLocaleString();
                        requestAnimationFrame(update);
                    }
                };

                update();
            });
        }

        function updateCategoryButtons() {
            categoryButtons.forEach(button => {
                button.classList.toggle('active', button.dataset.cat === activeCategory);
            });
        }

        function applyFilters() {
            const query = searchInput.value.trim().toLowerCase();
            let visibleCount = 0;

            cards.forEach(card => {
                const matchesCategory = activeCategory === 'all' || card.dataset.cat === activeCategory;
                const matchesSearch = !query || card.dataset.name.includes(query);
                const shouldShow = matchesCategory && matchesSearch;
                card.style.display = shouldShow ? 'block' : 'none';
                card.classList.remove('offer-match');
                if (shouldShow) {
                    visibleCount += 1;
                }
            });

            if (visibleCount === cards.length && !query && activeCategory === 'all') {
                filterStatus.innerText = 'Showing all menu items.';
            } else if (visibleCount === 0) {
                filterStatus.innerText = 'No items matched this filter. Try another search or category.';
            } else {
                const categoryLabel = activeCategory === 'all' ? 'all categories' : activeCategory;
                filterStatus.innerText = 'Showing ' + visibleCount + ' item(s) for ' + categoryLabel + (query ? ' matching "' + query + '".' : '.');
            }
        }

        categoryButtons.forEach(button => {
            button.addEventListener('click', function () {
                activeCategory = this.dataset.cat;
                updateCategoryButtons();
                applyFilters();
            });
        });

        searchButton.addEventListener('click', applyFilters);
        clearFiltersButton.addEventListener('click', function () {
            activeCategory = 'all';
            searchInput.value = '';
            updateCategoryButtons();
            applyFilters();
        });

        searchInput.addEventListener('keydown', function (event) {
            if (event.key === 'Enter') {
                event.preventDefault();
                applyFilters();
            }
        });

        offerButtons.forEach(button => {
            button.addEventListener('click', function () {
                activeCategory = this.dataset.offerCategory || 'all';
                searchInput.value = this.dataset.offerSearch || '';
                updateCategoryButtons();
                applyFilters();
                const visibleCards = cards.filter(card => card.style.display !== 'none');
                visibleCards.forEach(card => card.classList.add('offer-match'));
                if (visibleCards.length > 0) {
                    filterStatus.innerText = (this.dataset.offerLabel || 'Offer') + ' applied. Showing ' + visibleCards.length + ' matching item(s).';
                } else {
                    filterStatus.innerText = (this.dataset.offerLabel || 'Offer') + ' applied, but no matching menu items were found.';
                }
                document.getElementById('menu').scrollIntoView({ behavior: 'smooth' });
            });
        });

        menuPhotos.forEach(photo => {
            photo.addEventListener('error', function handleImageError() {
                const fallbackSrc = photo.dataset.fallbackSrc;
                if (fallbackSrc && photo.src !== fallbackSrc) {
                    photo.src = fallbackSrc;
                }
                photo.removeEventListener('error', handleImageError);
            });
        });

        animateCounters();
        updateCategoryButtons();
        applyFilters();

        const bookingWasSuccessful = Array.from(document.querySelectorAll('.flash-message.success'))
            .some(message => message.innerText.toLowerCase().includes('table has been booked successfully'));

        if (bookingWasSuccessful && window.location.hash === '#table-booking' && bookingSuccessModal) {
            bookingSuccessModal.classList.add('show');
            bookingSuccessModal.setAttribute('aria-hidden', 'false');
        }

        if (closeBookingSuccess) {
            closeBookingSuccess.addEventListener('click', function () {
                bookingSuccessModal.classList.remove('show');
                bookingSuccessModal.setAttribute('aria-hidden', 'true');
            });
        }

        if (bookingSuccessModal) {
            bookingSuccessModal.addEventListener('click', function (event) {
                if (event.target === bookingSuccessModal) {
                    bookingSuccessModal.classList.remove('show');
                    bookingSuccessModal.setAttribute('aria-hidden', 'true');
                }
            });
        }
    });
