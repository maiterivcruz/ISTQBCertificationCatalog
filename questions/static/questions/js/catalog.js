const filterContainer = document.getElementById('catalog-filter');
const categoryFilter = document.getElementById('category-filter');
const filterStatus = document.getElementById('filter-status');
const sections = [...document.querySelectorAll('.category-section')];
let appliedCategory = '';
let currentRequest = null;

filterContainer.hidden = false;

categoryFilter.addEventListener('change', async () => {
    if (currentRequest) currentRequest.abort();
    const controller = new AbortController();
    currentRequest = controller;
    const selectedCategory = categoryFilter.value;
    const url = new URL(filterContainer.dataset.apiUrl, window.location.origin);
    if (selectedCategory) url.searchParams.set('category', selectedCategory);
    filterStatus.textContent = 'Loading certifications...';
    filterContainer.setAttribute('aria-busy', 'true');

    try {
        const response = await fetch(url, {signal: controller.signal});
        if (!response.ok) throw new Error(`Server returned ${response.status}`);
        const certifications = await response.json();
        if (!Array.isArray(certifications) ||
            certifications.some(cert => !cert || typeof cert.id !== 'string')) {
            throw new Error('Invalid response from server');
        }
        if (currentRequest !== controller) return;

        const ids = new Set(certifications.map(cert => cert.id));
        sections.forEach(section => {
            const cards = [...section.querySelectorAll('.cert-card')];
            cards.forEach(card => card.hidden = !ids.has(card.dataset.certId));
            section.hidden = cards.every(card => card.hidden);
        });
        appliedCategory = selectedCategory;
        filterStatus.textContent = ids.size
            ? `${ids.size} certification(s) found.`
            : 'No certifications found for this category.';
    } catch (error) {
        if (currentRequest !== controller) return;
        categoryFilter.value = appliedCategory;
        filterStatus.textContent = `Unable to load certifications (${error.message}). Please try again.`;
    } finally {
        if (currentRequest === controller) {
            currentRequest = null;
            filterContainer.removeAttribute('aria-busy');
        }
    }
});
