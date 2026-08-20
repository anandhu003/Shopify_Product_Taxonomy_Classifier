// --- CSRF Token Helper ---
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function getCsrfToken() {
    const metaToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
    if (metaToken && metaToken.length > 10) return metaToken;
    const inputToken = document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
    if (inputToken && inputToken.length > 10) return inputToken;
    return getCookie('csrftoken') || '';
}

// --- Toast Notification ---
function showToast(message, duration = 3000) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.style.display = 'block';
    setTimeout(() => {
        toast.style.display = 'none';
    }, duration);
}

// --- Product Actions ---
async function approveProduct(productId) {
    try {
        const token = getCsrfToken();
        const response = await fetch(`/api/products/${productId}/approve/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            }
        });
        
        if (!response.ok) {
            const errorText = await response.text();
            let errJson;
            try { errJson = JSON.parse(errorText); } catch(e) {}
            alert('Error: ' + (errJson?.error || `HTTP ${response.status} - ${response.statusText}`));
            return;
        }

        const data = await response.json();
        if (data.success) {
            showToast(data.message || 'Product approved successfully!');
            updateClassificationUI(data.status, data.category, data.confidence || 1.0);
        } else {
            alert('Error: ' + (data.error || 'Failed to approve'));
        }
    } catch (e) {
        console.error("Exception in approveProduct:", e);
        alert('Network error while approving: ' + e.message);
    }
}

async function sendToReview(productId) {
    try {
        const token = getCsrfToken();
        const response = await fetch(`/api/products/${productId}/review/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            }
        });
        if (!response.ok) {
            alert(`Error: HTTP ${response.status}`);
            return;
        }
        const data = await response.json();
        if (data.success) {
            showToast(data.message || 'Product flagged for review');
            updateStatusBadge(data.status);
        }
    } catch (e) {
        console.error(e);
    }
}

async function retryClassification(productId) {
    try {
        showToast('Re-running classification...');
        const token = getCsrfToken();
        const response = await fetch(`/api/products/${productId}/retry/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            }
        });
        if (!response.ok) {
            alert(`Error: HTTP ${response.status}`);
            return;
        }
        const data = await response.json();
        if (data.success) {
            showToast(data.message || 'Product re-classified');
            window.location.reload();
        }
    } catch (e) {
        console.error(e);
    }
}

function updateStatusBadge(status) {
    const badge = document.getElementById('badgeStatus');
    if (badge) {
        badge.className = `badge badge-status-${status.toLowerCase()}`;
        badge.textContent = status.replace('_', ' ');
    }
}

function updateClassificationUI(status, categoryName, confidence) {
    updateStatusBadge(status);
    const catNameEl = document.getElementById('catName');
    if (catNameEl && categoryName) {
        catNameEl.textContent = categoryName;
    }
    const confValEl = document.getElementById('confValue');
    if (confValEl && confidence !== undefined) {
        confValEl.textContent = Number(confidence).toFixed(2);
    }
}

// --- Category Picker Modal ---
let activeModalProductId = null;

function openCategoryModal(productId) {
    activeModalProductId = productId;
    const modal = document.getElementById('categoryModal');
    const searchInput = document.getElementById('categorySearchInput');
    if (modal) {
        modal.classList.add('open');
        if (searchInput) {
            searchInput.value = '';
            searchInput.focus();
            searchCategories('');
        }
    }
}

function closeCategoryModal() {
    const modal = document.getElementById('categoryModal');
    if (modal) {
        modal.classList.remove('open');
    }
    activeModalProductId = null;
}

let searchDebounceTimer = null;
document.addEventListener('DOMContentLoaded', () => {
    const searchInput = document.getElementById('categorySearchInput');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchDebounceTimer);
            searchDebounceTimer = setTimeout(() => {
                searchCategories(e.target.value);
            }, 250);
        });
    }
});

async function searchCategories(query) {
    const container = document.getElementById('categorySearchResults');
    if (!container) return;
    container.innerHTML = '<div class="loading-state">Searching...</div>';

    try {
        const res = await fetch(`/api/taxonomy/search/?q=${encodeURIComponent(query)}`);
        const data = await res.json();
        
        if (!data.results || data.results.length === 0) {
            container.innerHTML = '<div class="text-muted-sm" style="padding:12px;">No matching categories found.</div>';
            return;
        }

        container.innerHTML = '';
        data.results.forEach(cat => {
            const row = document.createElement('div');
            row.className = 'cat-result-row';
            row.innerHTML = `
                <div class="cat-result-title">${cat.name}</div>
                <div class="cat-result-path">${cat.path}</div>
            `;
            row.onclick = () => selectCategoryFromModal(cat.id, cat.name, cat.path);
            container.appendChild(row);
        });
    } catch (e) {
        container.innerHTML = '<div class="text-danger" style="padding:12px;">Failed to search categories.</div>';
    }
}

async function selectDirectCategory(productId, categoryId, categoryName, categoryPath) {
    try {
        const token = getCsrfToken();
        const response = await fetch(`/api/products/${productId}/change-category/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': token,
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            },
            body: JSON.stringify({ category_id: categoryId })
        });
        if (!response.ok) {
            alert(`Error: HTTP ${response.status}`);
            return;
        }
        const data = await response.json();
        if (data.success) {
            showToast(data.message || 'Category updated and approved!');
            updateClassificationUI(data.status, categoryName, data.confidence);
            const pathEl = document.getElementById('catPath');
            if (pathEl && categoryPath) pathEl.textContent = categoryPath;
        }
    } catch (e) {
        console.error(e);
    }
}

async function selectCategoryFromModal(categoryId, categoryName, categoryPath) {
    if (!activeModalProductId) return;
    await selectDirectCategory(activeModalProductId, categoryId, categoryName, categoryPath);
    closeCategoryModal();
}

// --- Dashboard Batch Processing ---
async function triggerBatchProcessing(limit = 100) {
    const btn = document.getElementById('btnProcessBatch');
    const progContainer = document.getElementById('batchProgressContainer');
    const progBar = document.getElementById('batchProgressBar');
    const progStatus = document.getElementById('batchProgressStatus');

    if (btn) btn.disabled = true;
    if (progContainer) progContainer.style.display = 'block';
    if (progBar) progBar.style.width = '20%';
    if (progStatus) progStatus.textContent = `Processing next batch of ${limit} products...`;

    try {
        const token = getCsrfToken();
        const formData = new FormData();
        formData.append('limit', limit);

        const response = await fetch('/api/process/', {
            method: 'POST',
            headers: {
                'X-CSRFToken': token,
            },
            body: formData
        });

        if (!response.ok) {
            if (progStatus) progStatus.textContent = `Error: HTTP ${response.status}`;
            if (btn) btn.disabled = false;
            return;
        }

        const data = await response.json();
        if (data.success) {
            if (progBar) progBar.style.width = '100%';
            if (progStatus) {
                progStatus.textContent = `Completed batch! Processed: ${data.processed} (Completed: ${data.completed}, Review: ${data.manual_review}, Failed: ${data.failed}). Remaining pending: ${data.remaining}`;
            }
            showToast(`Processed ${data.processed} products successfully!`);
            setTimeout(() => {
                window.location.reload();
            }, 1200);
        }
    } catch (e) {
        console.error(e);
        if (progStatus) progStatus.textContent = 'Error processing batch.';
        if (btn) btn.disabled = false;
    }
}
