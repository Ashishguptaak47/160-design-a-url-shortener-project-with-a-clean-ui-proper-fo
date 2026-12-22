document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('shorten-form');
    const toast = document.getElementById('toast');

    function showToast(msg, isError = false) {
        if (!toast) return;
        toast.innerText = msg;
        toast.className = `fixed bottom-5 right-5 px-4 py-3 rounded-lg shadow-lg text-white font-medium z-50 transition ${isError ? 'bg-rose-600' : 'bg-emerald-600'}`;
        toast.classList.remove('hidden');
        setTimeout(() => toast.classList.add('hidden'), 3000);
    }

    window.copyToClipboard = async function (text) {
        try {
            await navigator.clipboard.writeText(text);
            showToast('Copied short link to clipboard!');
        } catch (err) {
            showToast('Failed to copy', true);
        }
    };

    window.deleteLink = async function (code) {
        if (!confirm(`Are you sure you want to delete short link '${code}'?`)) return;
        try {
            const res = await fetch(`/api/links/${code}`, { method: 'DELETE' });
            if (res.ok) {
                showToast('Link removed successfully');
                setTimeout(() => window.location.reload(), 600);
            } else {
                const data = await res.json();
                showToast(data.detail || 'Error deleting link', true);
            }
        } catch (err) {
            showToast('Network error deleting link', true);
        }
    };

    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const url = document.getElementById('original_url').value.trim();
            const customCode = document.getElementById('custom_code').value.trim();

            try {
                const payload = { url: url };
                if (customCode) payload.custom_code = customCode;

                const res = await fetch('/api/shorten', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });

                const data = await res.json();
                if (!res.ok) {
                    showToast(data.detail || 'Failed to shorten URL', true);
                    return;
                }

                showToast('Short URL generated!');
                setTimeout(() => window.location.reload(), 500);
            } catch (err) {
                showToast('Connection error', true);
            }
        });
    }
});
