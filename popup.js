// DOM Elements
const apiToggle = document.getElementById('apiToggle');
const apiContent = document.getElementById('apiContent');
const apiStatus = document.getElementById('apiStatus');
const apiKeyInput = document.getElementById('apiKey');
const saveApiKeyBtn = document.getElementById('saveApiKey');
const youtubeLinksInput = document.getElementById('youtubeLinks');
const summarizeBtn = document.getElementById('summarizeBtn');
const resultsSection = document.getElementById('resultsSection');
const resultsDiv = document.getElementById('results');
const progressSection = document.getElementById('progressSection');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');

// Gemini API endpoint
const GEMINI_API_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent';

// Prompt for summarization
const SUMMARY_PROMPT = `Bạn là một trợ lý AI chuyên tóm tắt video YouTube. Hãy tóm tắt video này một cách chi tiết và có cấu trúc.

Định dạng output:
## Tổng quan
[Mô tả ngắn gọn về chủ đề video trong 2-3 câu]

## Các điểm chính
- [Điểm 1]
- [Điểm 2]
- [Điểm 3]
...

## Chi tiết nội dung
[Tóm tắt chi tiết từng phần của video với bullet points]

## Kết luận
[Kết luận và takeaways quan trọng]

Hãy viết bằng tiếng Việt, rõ ràng và dễ hiểu.`;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  loadApiKey();
});

// Toggle API section
apiToggle.addEventListener('click', () => {
  apiContent.classList.toggle('show');
});

// Save API Key
saveApiKeyBtn.addEventListener('click', () => {
  const apiKey = apiKeyInput.value.trim();
  if (apiKey) {
    chrome.storage.local.set({ geminiApiKey: apiKey }, () => {
      updateApiStatus(true);
      apiKeyInput.value = '';
      apiContent.classList.remove('show');
      showNotification('API Key đã được lưu!');
    });
  }
});

// Load API Key
function loadApiKey() {
  chrome.storage.local.get(['geminiApiKey'], (result) => {
    if (result.geminiApiKey) {
      updateApiStatus(true);
    } else {
      updateApiStatus(false);
    }
  });
}

// Update API status
function updateApiStatus(isActive) {
  if (isActive) {
    apiStatus.textContent = 'Đã cài đặt';
    apiStatus.classList.add('active');
  } else {
    apiStatus.textContent = 'Chưa cài đặt';
    apiStatus.classList.remove('active');
  }
}

// Extract YouTube video ID
function extractVideoId(url) {
  const patterns = [
    /(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([^&\n?#]+)/,
    /youtube\.com\/shorts\/([^&\n?#]+)/
  ];

  for (const pattern of patterns) {
    const match = url.match(pattern);
    if (match) return match[1];
  }
  return null;
}

// Parse YouTube links
function parseYouTubeLinks(text) {
  const lines = text.split('\n').map(line => line.trim()).filter(line => line);
  const validLinks = [];

  for (const line of lines) {
    const videoId = extractVideoId(line);
    if (videoId) {
      validLinks.push({
        url: line,
        videoId: videoId
      });
    }
  }

  return validLinks;
}

// Summarize button click
summarizeBtn.addEventListener('click', async () => {
  const links = parseYouTubeLinks(youtubeLinksInput.value);

  if (links.length === 0) {
    showNotification('Vui lòng nhập ít nhất một link YouTube hợp lệ!', 'error');
    return;
  }

  // Get API key
  chrome.storage.local.get(['geminiApiKey'], async (result) => {
    if (!result.geminiApiKey) {
      showNotification('Vui lòng nhập API Key trước!', 'error');
      apiContent.classList.add('show');
      return;
    }

    await processVideos(links, result.geminiApiKey);
  });
});

// Process videos
async function processVideos(links, apiKey) {
  // Update UI
  summarizeBtn.disabled = true;
  summarizeBtn.querySelector('.btn-text').style.display = 'none';
  summarizeBtn.querySelector('.btn-loading').style.display = 'inline';
  progressSection.style.display = 'block';
  resultsSection.style.display = 'block';
  resultsDiv.innerHTML = '';

  const results = [];

  for (let i = 0; i < links.length; i++) {
    const link = links[i];
    updateProgress(i, links.length);

    try {
      const summary = await summarizeVideo(link.url, apiKey);
      results.push({
        url: link.url,
        videoId: link.videoId,
        summary: summary,
        error: null
      });
    } catch (error) {
      results.push({
        url: link.url,
        videoId: link.videoId,
        summary: null,
        error: error.message
      });
    }

    // Render result immediately
    renderResult(results[results.length - 1], i);
  }

  // Complete
  updateProgress(links.length, links.length);
  summarizeBtn.disabled = false;
  summarizeBtn.querySelector('.btn-text').style.display = 'inline';
  summarizeBtn.querySelector('.btn-loading').style.display = 'none';

  setTimeout(() => {
    progressSection.style.display = 'none';
  }, 1000);
}

// Summarize a single video using Gemini API
async function summarizeVideo(url, apiKey) {
  const response = await fetch(`${GEMINI_API_URL}?key=${apiKey}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      contents: [{
        parts: [
          {
            text: SUMMARY_PROMPT
          },
          {
            fileData: {
              mimeType: "video/youtube",
              fileUri: url
            }
          }
        ]
      }],
      generationConfig: {
        temperature: 0.7,
        maxOutputTokens: 2048
      }
    })
  });

  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error?.message || 'Lỗi khi gọi Gemini API');
  }

  const data = await response.json();

  if (data.candidates && data.candidates[0]?.content?.parts?.[0]?.text) {
    return data.candidates[0].content.parts[0].text;
  }

  throw new Error('Không nhận được kết quả từ Gemini');
}

// Update progress bar
function updateProgress(current, total) {
  const percent = total > 0 ? (current / total) * 100 : 0;
  progressFill.style.width = `${percent}%`;
  progressText.textContent = `Đang xử lý ${current}/${total} video...`;
}

// Render a single result
function renderResult(result, index) {
  const resultItem = document.createElement('div');
  resultItem.className = 'result-item';

  const title = result.error
    ? `Video ${index + 1}: Lỗi`
    : `Video ${index + 1}: ${result.url.substring(0, 50)}...`;

  resultItem.innerHTML = `
    <div class="result-header" onclick="toggleResult(this)">
      <span class="result-title">${escapeHtml(title)}</span>
      <span class="result-toggle">▼</span>
    </div>
    <div class="result-content ${index === 0 ? 'show' : ''}">
      ${result.error
        ? `<div class="result-error">Lỗi: ${escapeHtml(result.error)}</div>`
        : formatSummary(result.summary)
      }
      ${!result.error ? `<button class="copy-btn" onclick="copyToClipboard(this, ${index})">Copy</button>` : ''}
    </div>
  `;

  // Store summary for copy
  if (!result.error) {
    resultItem.dataset.summary = result.summary;
  }

  resultsDiv.appendChild(resultItem);

  // Auto expand first result
  if (index === 0) {
    const toggle = resultItem.querySelector('.result-toggle');
    toggle.classList.add('expanded');
  }
}

// Toggle result expansion
window.toggleResult = function(header) {
  const content = header.nextElementSibling;
  const toggle = header.querySelector('.result-toggle');
  content.classList.toggle('show');
  toggle.classList.toggle('expanded');
};

// Copy to clipboard
window.copyToClipboard = function(btn, index) {
  const resultItem = btn.closest('.result-item');
  const summary = resultItem.dataset.summary;

  navigator.clipboard.writeText(summary).then(() => {
    btn.textContent = 'Đã copy!';
    btn.classList.add('copied');
    setTimeout(() => {
      btn.textContent = 'Copy';
      btn.classList.remove('copied');
    }, 2000);
  });
};

// Format summary with markdown-like styling
function formatSummary(text) {
  // Escape HTML first to prevent XSS
  text = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  
  // Convert markdown headers (## and ###)
  text = text.replace(/^## (.+)$/gm, '<h3>$1</h3>');
  text = text.replace(/^### (.+)$/gm, '<h4>$1</h4>');
  
  // Convert bold text (**text** or __text__)
  text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
  text = text.replace(/__(.+?)__/g, '<strong>$1</strong>');
  
  // Convert italic text (*text* or _text_)
  text = text.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  text = text.replace(/_([^_]+)_/g, '<em>$1</em>');
  
  // Convert bullet points (- item or * item)
  text = text.replace(/^[\-\*] (.+)$/gm, '<li>$1</li>');
  
  // Wrap consecutive li elements in ul
  text = text.replace(/(<li>[\s\S]*?<\/li>)(?=\s*<li>|$)/g, function(match) {
    return match;
  });
  
  // Group li elements into ul
  let lines = text.split('\n');
  let result = [];
  let inList = false;
  
  for (let line of lines) {
    if (line.includes('<li>')) {
      if (!inList) {
        result.push('<ul>');
        inList = true;
      }
      result.push(line);
    } else {
      if (inList) {
        result.push('</ul>');
        inList = false;
      }
      result.push(line);
    }
  }
  if (inList) {
    result.push('</ul>');
  }
  text = result.join('\n');
  
  // Convert line breaks to proper paragraphs
  text = text.replace(/\n\n+/g, '</p><p>');
  text = text.replace(/\n/g, '<br>');
  
  // Remove br after block elements
  text = text.replace(/<\/(h3|h4|ul|li)><br>/g, '</$1>');
  text = text.replace(/<br><(h3|h4|ul)/g, '<$1');
  
  // Clean up empty paragraphs
  text = text.replace(/<p>\s*<\/p>/g, '');
  text = text.replace(/<p><(h3|h4|ul)/g, '<$1');
  text = text.replace(/<\/(h3|h4|ul)><\/p>/g, '</$1>');
  
  // Wrap in paragraph if needed
  if (!text.startsWith('<')) {
    text = '<p>' + text + '</p>';
  }
  
  // Clean up any remaining issues
  text = text.replace(/<p><\/p>/g, '');
  text = text.replace(/<br><br>/g, '<br>');

  return text;
}

// Escape HTML
function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// Show notification
function showNotification(message, type = 'success') {
  // Simple alert for now
  alert(message);
}
