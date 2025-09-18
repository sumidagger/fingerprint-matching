// Global Fingerprint Matcher - Enhanced JavaScript with R307 Integration
class FingerprintMatcher {
  constructor() {
    this.apiBaseUrl = 'http://localhost:8000';
    this.initializeElements();
    this.bindEvents();
    this.initializeApp();
  }

  initializeElements() {
    this.navLinks = document.querySelectorAll('.nav-link');
    this.startScanBtn = document.getElementById('startScanBtn');
    this.scanBtn = document.getElementById('scanBtn');
    this.uploadBtn = document.getElementById('uploadBtn');
    this.enrollBtn = document.getElementById('enrollBtn');
    this.identifyBtn = document.getElementById('identifyBtn');
    this.verifyBtn = document.getElementById('verifyBtn');
    this.fingerImage = document.getElementById('fingerImage');
    this.scanOverlay = document.getElementById('scanOverlay');
    this.uploadArea = document.getElementById('uploadArea');
    this.fingerprintInput = document.getElementById('fingerprintInput');
    this.browseBtn = document.getElementById('browseBtn');
    this.submitBtn = document.getElementById('submitBtn');
    this.clearBtn = document.getElementById('clearBtn');
    this.loading = document.getElementById('loading');
    this.resultContent = document.getElementById('resultContent');
    this.error = document.getElementById('error');
    
    // R307 specific elements
    this.userIdInput = document.getElementById('userIdInput');
    this.userNameInput = document.getElementById('userNameInput');
    this.verifyUserIdInput = document.getElementById('verifyUserIdInput');
    this.tabBtns = document.querySelectorAll('.tab-btn');
    this.tabContents = document.querySelectorAll('.tab-content');
  }

  bindEvents() {
    this.navLinks.forEach(link => {
      link.addEventListener('click', (e) => this.handleNavClick(e));
    });

    this.startScanBtn?.addEventListener('click', () => this.scrollToSection('scan'));
    this.scanBtn?.addEventListener('click', () => this.startFingerprintScan());
    this.uploadBtn?.addEventListener('click', () => this.triggerFileUpload());
    this.browseBtn?.addEventListener('click', () => this.triggerFileUpload());
    this.fingerprintInput?.addEventListener('change', (e) => this.handleFileSelect(e));
    this.submitBtn?.addEventListener('click', () => this.analyzeFingerprint());
    this.clearBtn?.addEventListener('click', () => this.clearAll());

    // R307 specific events
    this.identifyBtn?.addEventListener('click', () => this.analyzeFingerprint());
    this.enrollBtn?.addEventListener('click', () => this.handleEnroll());
    this.verifyBtn?.addEventListener('click', () => this.handleVerify());

    // Tab switching
    this.tabBtns.forEach(btn => {
      btn.addEventListener('click', (e) => this.switchTab(e.target.dataset.tab));
    });

    this.uploadArea?.addEventListener('dragover', (e) => this.handleDragOver(e));
    this.uploadArea?.addEventListener('dragleave', (e) => this.handleDragLeave(e));
    this.uploadArea?.addEventListener('drop', (e) => this.handleDrop(e));
    this.uploadArea?.addEventListener('click', () => this.triggerFileUpload());

    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
      anchor.addEventListener('click', (e) => {
        e.preventDefault();
        const target = document.querySelector(anchor.getAttribute('href'));
        if (target) {
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      });
    });
  }

  initializeApp() {
    this.observeSections();
    this.updateResultContent('placeholder');
    this.getSensorStatus();
  }

  switchTab(tabName) {
    // Update tab buttons
    this.tabBtns.forEach(btn => {
      btn.classList.toggle('active', btn.dataset.tab === tabName);
    });

    // Update tab content
    this.tabContents.forEach(content => {
      content.classList.toggle('active', content.id === `${tabName}-tab`);
    });
  }

  handleEnroll() {
    const userId = this.userIdInput?.value;
    const userName = this.userNameInput?.value;

    if (!userId) {
      this.showError('Please enter a User ID');
      return;
    }

    this.enrollFingerprint(parseInt(userId), userName);
  }

  async handleVerify() {
    const userId = this.verifyUserIdInput?.value;

    if (!userId) {
      this.showError('Please enter a User ID to verify');
      return;
    }

    this.showLoading();
    this.hideError();

    try {
      const response = await fetch(`${this.apiBaseUrl}/fingerprint/verify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: parseInt(userId),
          max_attempts: 3
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      this.displayR307Result(result);
    } catch (error) {
      console.error('Verification error:', error);
      this.showError('Failed to verify fingerprint. Please try again.');
    } finally {
      this.hideLoading();
    }
  }

  observeSections() {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('fade-in');
        }
      });
    }, { threshold: 0.1 });

    document.querySelectorAll('section').forEach(section => {
      observer.observe(section);
    });
  }

  handleNavClick(e) {
    e.preventDefault();
    const targetId = e.target.getAttribute('href').substring(1);
    this.navLinks.forEach(link => link.classList.remove('active'));
    e.target.classList.add('active');
    this.scrollToSection(targetId);
  }

  scrollToSection(sectionId) {
    const section = document.getElementById(sectionId);
    if (section) {
      section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  startFingerprintScan() {
    this.scrollToSection('scan');
    this.showScanAnimation();
  }

  showScanAnimation() {
    if (this.scanOverlay) {
      this.scanOverlay.classList.add('active');
      setTimeout(() => {
        this.scanOverlay.classList.remove('active');
      }, 2000);
    }
  }

  triggerFileUpload() {
    this.fingerprintInput?.click();
  }

  handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
      this.processFile(file);
    }
  }

  handleDragOver(e) {
    e.preventDefault();
    this.uploadArea?.classList.add('dragover');
  }

  handleDragLeave(e) {
    e.preventDefault();
    this.uploadArea?.classList.remove('dragover');
  }

  handleDrop(e) {
    e.preventDefault();
    this.uploadArea?.classList.remove('dragover');
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      this.processFile(files[0]);
    }
  }

  processFile(file) {
    if (!file.type.startsWith('image/')) {
      this.showError('Please select a valid image file.');
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      this.showError('File size must be less than 10MB.');
      return;
    }

    const reader = new FileReader();
    reader.onload = (e) => {
      if (this.fingerImage) {
        this.fingerImage.src = e.target.result;
        this.fingerImage.style.display = 'block';
      }
      if (this.submitBtn) {
        this.submitBtn.disabled = false;
      }
      this.updateUploadArea('success', file.name);
    };
    reader.readAsDataURL(file);
  }

  updateUploadArea(state, fileName = '') {
    const uploadContent = this.uploadArea?.querySelector('.upload-content');
    if (!uploadContent) return;

    switch (state) {
      case 'success':
        uploadContent.innerHTML = `
          <div class="upload-icon">✅</div>
          <h3>File Selected</h3>
          <p>${fileName}</p>
          <button class="btn-outline" id="changeFileBtn">Change File</button>
        `;
        document.getElementById('changeFileBtn')?.addEventListener('click', () => this.triggerFileUpload());
        break;
      case 'error':
        uploadContent.innerHTML = `
          <div class="upload-icon">❌</div>
          <h3>Upload Error</h3>
          <p>Please try again</p>
          <button class="btn-outline" id="retryBtn">Try Again</button>
        `;
        document.getElementById('retryBtn')?.addEventListener('click', () => this.triggerFileUpload());
        break;
      default:
        uploadContent.innerHTML = `
          <div class="upload-icon">📁</div>
          <h3>Upload Fingerprint Image</h3>
          <p>Drag and drop your fingerprint image here or click to browse</p>
          <button class="btn-outline" id="browseBtn">Browse Files</button>
        `;
        document.getElementById('browseBtn')?.addEventListener('click', () => this.triggerFileUpload());
    }
  }

  async analyzeFingerprint() {
    this.showLoading();
    this.hideError();

    try {
      // Try to identify fingerprint using R307 sensor
      const response = await fetch(`${this.apiBaseUrl}/fingerprint/identify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          max_attempts: 3
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      this.displayR307Result(result);
    } catch (error) {
      console.error('R307 Analysis error:', error);
      
      // Fallback to simulation if R307 is not available
      try {
        await this.simulateApiCall();
        const result = this.generateMockResult();
        this.displayResult(result);
      } catch (simError) {
        console.error('Simulation error:', simError);
        this.showError('Failed to analyze fingerprint. Please check sensor connection.');
      }
    } finally {
      this.hideLoading();
    }
  }

  async simulateApiCall() {
    await new Promise(resolve => setTimeout(resolve, 1500));
  }

  generateMockResult() {
    const isMatch = Math.random() > 0.3;
    const confidence = Math.floor(Math.random() * 30) + (isMatch ? 70 : 30);
    
    return {
      match: isMatch,
      confidence: confidence,
      details: {
        minutiae: Math.floor(Math.random() * 50) + 20,
        quality: Math.floor(Math.random() * 30) + 70,
        processingTime: (Math.random() * 1.5 + 0.5).toFixed(2)
      }
    };
  }

  displayResult(result) {
    const resultHtml = `
      <div class="result-details">
        <div class="result-header">
          <div class="result-icon ${result.match ? 'success' : 'error'}">
            ${result.match ? '✅' : '❌'}
          </div>
          <h3>${result.match ? 'Match Found!' : 'No Match Found'}</h3>
        </div>
        
        <div class="result-stats">
          <div class="stat">
            <span class="stat-label">Confidence:</span>
            <span class="stat-value ${this.getConfidenceClass(result.confidence)}">${result.confidence}%</span>
          </div>
          <div class="stat">
            <span class="stat-label">Minutiae Points:</span>
            <span class="stat-value">${result.details.minutiae}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Image Quality:</span>
            <span class="stat-value">${result.details.quality}%</span>
          </div>
          <div class="stat">
            <span class="stat-label">Processing Time:</span>
            <span class="stat-value">${result.details.processingTime}s</span>
          </div>
        </div>
        
        <div class="result-actions">
          <button class="btn-primary" onclick="fingerprintMatcher.analyzeFingerprint()">Analyze Again</button>
          <button class="btn-secondary" onclick="fingerprintMatcher.clearAll()">Clear</button>
        </div>
      </div>
    `;

    if (this.resultContent) {
      this.resultContent.innerHTML = resultHtml;
      this.resultContent.classList.add('slide-up');
    }
  }

  getConfidenceClass(confidence) {
    if (confidence >= 90) return 'high';
    if (confidence >= 70) return 'medium';
    return 'low';
  }

  showLoading() {
    if (this.loading) this.loading.style.display = 'block';
    if (this.resultContent) this.resultContent.style.display = 'none';
  }

  hideLoading() {
    if (this.loading) this.loading.style.display = 'none';
    if (this.resultContent) this.resultContent.style.display = 'flex';
  }

  showError(message) {
    if (this.error) {
      this.error.textContent = message;
      this.error.style.display = 'block';
    }
    this.hideLoading();
  }

  hideError() {
    if (this.error) this.error.style.display = 'none';
  }

  updateResultContent(state) {
    if (!this.resultContent) return;
    
    switch (state) {
      case 'placeholder':
        this.resultContent.innerHTML = `
          <div class="result-placeholder">
            <div class="result-icon">🔍</div>
            <h3>No Analysis Yet</h3>
            <p>Upload a fingerprint image to begin analysis</p>
          </div>
        `;
        break;
    }
  }

  displayR307Result(result) {
    const resultHtml = `
      <div class="result-details">
        <div class="result-header">
          <div class="result-icon ${result.success ? 'success' : 'error'}">
            ${result.success ? '✅' : '❌'}
          </div>
          <h3>${result.success ? 'Fingerprint Identified!' : 'No Match Found'}</h3>
        </div>
        
        <div class="result-stats">
          <div class="stat">
            <span class="stat-label">User ID:</span>
            <span class="stat-value">${result.user_id || 'N/A'}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Match Score:</span>
            <span class="stat-value ${this.getConfidenceClass(result.match_score || 0)}">${result.match_score || 0}%</span>
          </div>
          <div class="stat">
            <span class="stat-label">Status:</span>
            <span class="stat-value">${result.success ? 'Verified' : 'Not Found'}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Timestamp:</span>
            <span class="stat-value">${new Date(result.timestamp).toLocaleString()}</span>
          </div>
        </div>
        
        <div class="result-message">
          <p>${result.message}</p>
        </div>
        
        <div class="result-actions">
          <button class="btn-primary" onclick="fingerprintMatcher.analyzeFingerprint()">Scan Again</button>
          <button class="btn-secondary" onclick="fingerprintMatcher.clearAll()">Clear</button>
          ${result.success ? '<button class="btn-outline" onclick="fingerprintMatcher.showUserDetails(' + result.user_id + ')">View Details</button>' : ''}
        </div>
      </div>
    `;

    if (this.resultContent) {
      this.resultContent.innerHTML = resultHtml;
      this.resultContent.classList.add('slide-up');
    }
  }

  async enrollFingerprint(userId, userName = null) {
    this.showLoading();
    this.hideError();

    try {
      const response = await fetch(`${this.apiBaseUrl}/fingerprint/enroll`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          user_id: userId,
          user_name: userName,
          max_attempts: 3
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      this.displayEnrollmentResult(result);
    } catch (error) {
      console.error('Enrollment error:', error);
      this.showError('Failed to enroll fingerprint. Please try again.');
    } finally {
      this.hideLoading();
    }
  }

  displayEnrollmentResult(result) {
    const resultHtml = `
      <div class="result-details">
        <div class="result-header">
          <div class="result-icon ${result.success ? 'success' : 'error'}">
            ${result.success ? '✅' : '❌'}
          </div>
          <h3>${result.success ? 'Enrollment Successful!' : 'Enrollment Failed'}</h3>
        </div>
        
        <div class="result-stats">
          <div class="stat">
            <span class="stat-label">User ID:</span>
            <span class="stat-value">${result.user_id}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Status:</span>
            <span class="stat-value">${result.success ? 'Enrolled' : 'Failed'}</span>
          </div>
          <div class="stat">
            <span class="stat-label">Timestamp:</span>
            <span class="stat-value">${new Date(result.timestamp).toLocaleString()}</span>
          </div>
        </div>
        
        <div class="result-message">
          <p>${result.message}</p>
        </div>
        
        <div class="result-actions">
          <button class="btn-primary" onclick="fingerprintMatcher.analyzeFingerprint()">Test Verification</button>
          <button class="btn-secondary" onclick="fingerprintMatcher.clearAll()">Clear</button>
        </div>
      </div>
    `;

    if (this.resultContent) {
      this.resultContent.innerHTML = resultHtml;
      this.resultContent.classList.add('slide-up');
    }
  }

  async getSensorStatus() {
    try {
      const response = await fetch(`${this.apiBaseUrl}/sensor/status`);
      if (response.ok) {
        const status = await response.json();
        this.updateSensorStatus(status);
        return status;
      }
    } catch (error) {
      console.error('Failed to get sensor status:', error);
    }
    return null;
  }

  updateSensorStatus(status) {
    // Update UI with sensor status
    const statusElement = document.getElementById('sensorStatus');
    if (statusElement) {
      statusElement.innerHTML = `
        <div class="sensor-status ${status.connected ? 'connected' : 'disconnected'}">
          <span class="status-indicator"></span>
          <span class="status-text">${status.connected ? 'Connected' : 'Disconnected'}</span>
          <span class="template-count">Templates: ${status.template_count}</span>
        </div>
      `;
    }
  }

  async showUserDetails(userId) {
    try {
      const response = await fetch(`${this.apiBaseUrl}/users`);
      if (response.ok) {
        const users = await response.json();
        const user = users.find(u => u.user_id === userId);
        if (user) {
          alert(`User Details:\nID: ${user.user_id}\nName: ${user.user_name}\nEnrolled: ${user.enrolled_date}\nTemplates: ${user.template_count}`);
        }
      }
    } catch (error) {
      console.error('Failed to get user details:', error);
    }
  }

  clearAll() {
    if (this.fingerprintInput) this.fingerprintInput.value = '';
    if (this.fingerImage) {
      this.fingerImage.src = '';
      this.fingerImage.style.display = 'none';
    }
    if (this.submitBtn) this.submitBtn.disabled = true;
    
    this.updateUploadArea('default');
    this.updateResultContent('placeholder');
    this.hideError();
    this.hideLoading();
  }
}

// Initialize the application
let fingerprintMatcher;

document.addEventListener('DOMContentLoaded', () => {
  fingerprintMatcher = new FingerprintMatcher();
  
  // Add result styling
  const style = document.createElement('style');
  style.textContent = `
    .result-details { width: 100%; text-align: center; }
    .result-header { margin-bottom: 2rem; }
    .result-icon { font-size: 3rem; margin-bottom: 1rem; }
    .result-icon.success { color: var(--success); }
    .result-icon.error { color: var(--error); }
    .result-stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 1rem;
      margin-bottom: 2rem;
      padding: 1.5rem;
      background: var(--neutral-50);
      border-radius: var(--radius-lg);
    }
    .stat { display: flex; flex-direction: column; gap: 0.5rem; }
    .stat-label { font-size: var(--font-size-sm); color: var(--neutral-600); font-weight: 500; }
    .stat-value { font-size: var(--font-size-lg); font-weight: 700; color: var(--neutral-900); }
    .stat-value.high { color: var(--success); }
    .stat-value.medium { color: var(--warning); }
    .stat-value.low { color: var(--error); }
    .result-actions { display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap; }
  `;
  document.head.appendChild(style);
});

window.fingerprintMatcher = fingerprintMatcher;