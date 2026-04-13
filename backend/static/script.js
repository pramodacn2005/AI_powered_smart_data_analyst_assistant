// script.js

const API_BASE = 'http://127.0.0.1:8000'; // Adjust if backend is on different port

let currentDatasetId = null;
let currentAnalysisData = null;
let chartControlSummary = null;

// Utility functions
function getToken() {
    return localStorage.getItem('token');
}

function setToken(token) {
    localStorage.setItem('token', token);
}

function clearToken() {
    localStorage.removeItem('token');
}

function showError(elementId, message) {
    const el = document.getElementById(elementId);
    if (!el) {
        console.warn(`Message element not found: ${elementId}`);
        return;
    }
    let text = '';
    if (typeof message === 'string') {
        text = message;
    } else if (message && typeof message === 'object') {
        if (message.detail) {
            text = typeof message.detail === 'string' ? message.detail : JSON.stringify(message.detail);
        } else {
            text = JSON.stringify(message);
        }
    } else {
        text = String(message);
    }
    el.textContent = text;
    el.classList.remove('hidden', 'text-green-500', 'bg-emerald-50', 'border-emerald-200');
    el.classList.add('text-red-600');
    if (elementId === 'chartMessage') {
        el.classList.remove('border-emerald-200', 'bg-emerald-50', 'text-green-600');
        el.classList.add('border-red-200', 'bg-red-50');
    }
}

function hideError(elementId) {
    const el = document.getElementById(elementId);
    if (!el) {
        return;
    }
    el.classList.add('hidden');
}

function showSuccess(elementId, message) {
    const el = document.getElementById(elementId);
    if (!el) {
        console.warn(`Message element not found: ${elementId}`);
        return;
    }
    el.textContent = message;
    el.classList.remove('hidden', 'text-red-600', 'bg-red-50', 'border-red-200');
    el.classList.add('text-green-600');
    if (elementId === 'chartMessage') {
        el.classList.remove('border-red-200', 'bg-red-50', 'text-red-600');
        el.classList.add('border-emerald-200', 'bg-emerald-50');
    }
}

function setLoading(buttonId, loading) {
    const btn = document.getElementById(buttonId);
    const originalText = btn.dataset.originalText || btn.textContent;

    if (!btn.dataset.originalText) {
        btn.dataset.originalText = originalText;
    }

    if (loading) {
        btn.disabled = true;
        btn.innerHTML = '<span class="inline-block mr-2">⏳</span>Loading...';
        btn.classList.add('opacity-50', 'cursor-not-allowed');
    } else {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.originalText;
        btn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
}

// Generate chart explanation based on chart type
function generateChartExplanation(chartType, xColumn, yColumn) {
    const explanations = {
        bar: `This bar chart displays the distribution of ${yColumn} across different categories of ${xColumn}. Each bar represents a distinct category, allowing for easy comparison of values.`,
        line: `This line chart shows trends in ${yColumn} over ${xColumn}. The connected points reveal patterns and changes across the data range.`,
        pie: `This pie chart illustrates the proportion of each category in ${xColumn} relative to the total ${yColumn}. Each slice represents a portion of the whole.`,
        scatter: `This scatter plot shows the relationship between ${xColumn} and ${yColumn}. Points are scattered to visualize correlations and patterns in the data.`,
        histogram: `This histogram displays the frequency distribution of ${xColumn}. It shows how often values fall into specific ranges or bins.`
    };
    return explanations[chartType] || 'This chart visualizes the selected data.';
}

function getColumnType(columnName) {
    if (!chartControlSummary || !chartControlSummary.data_types) {
        return '';
    }
    return String(chartControlSummary.data_types[columnName] || '').toLowerCase();
}

function isNumericColumn(columnName) {
    const dtype = getColumnType(columnName);
    return dtype.includes('int') || dtype.includes('float') || dtype.includes('number') || dtype.includes('double') || dtype.includes('decimal');
}

function validateCustomChartSelection(chartType, xColumn, yColumn) {
    if (!currentDatasetId) {
        return 'Please upload a dataset before generating a chart.';
    }

    if (!xColumn || !yColumn) {
        return 'Please select all chart options.';
    }

    const xIsNumeric = isNumericColumn(xColumn);
    const yIsNumeric = isNumericColumn(yColumn);

    if (chartType === 'pie') {
        if (xColumn === yColumn) {
            return 'Pie chart needs two different columns: a category column and a numeric value column.';
        }
        if (xIsNumeric) {
            return `Pie chart cannot use '${xColumn}' as the category column. Choose a text or category column.`;
        }
        if (!yIsNumeric) {
            return `Pie chart cannot use '${yColumn}' as the value column. Choose a numeric column.`;
        }
    }

    if (chartType === 'line') {
        if (!yIsNumeric) {
            return `Line chart cannot use '${yColumn}' as the Y series. Choose a numeric column.`;
        }
    }

    if (chartType === 'bar') {
        if (!yIsNumeric) {
            return `Bar chart cannot use '${yColumn}' as the value column. Choose a numeric column.`;
        }
        if (xColumn === yColumn) {
            return 'Bar chart works better with different columns for category and value. Please choose another X or Y column.';
        }
    }

    return null;
}

// Login
if (document.getElementById('loginForm')) {
    document.getElementById('loginBtn').dataset.originalText = 'Login';
    document.getElementById('loginForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        hideError('errorMessage');
        setLoading('loginBtn', true);
        const formData = new FormData(e.target);
        try {
            const response = await fetch(`${API_BASE}/api/v1/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: formData.get('email'),
                    password: formData.get('password')
                })
            });
            const data = await response.json();
            if (response.ok) {
                setToken(data.access_token);
                window.location.href = 'dashboard.html';
            } else {
                showError('errorMessage', data.detail || 'Login failed');
            }
        } catch (error) {
            showError('errorMessage', 'Network error');
        } finally {
            setLoading('loginBtn', false);
        }
    });
}

// Register
if (document.getElementById('registerForm')) {
    document.getElementById('registerBtn').dataset.originalText = 'Register';
    document.getElementById('registerForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        hideError('errorMessage');
        setLoading('registerBtn', true);
        const formData = new FormData(e.target);
        if (formData.get('password') !== formData.get('confirmPassword')) {
            showError('errorMessage', 'Passwords do not match');
            setLoading('registerBtn', false);
            return;
        }
        try {
            const response = await fetch(`${API_BASE}/api/v1/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    name: formData.get('name'),
                    email: formData.get('email'),
                    password: formData.get('password')
                })
            });
            const data = await response.json();
            if (response.ok) {
                alert('Registration successful! Please login.');
                window.location.href = 'login.html';
            } else {
                showError('errorMessage', data.detail || 'Registration failed');
            }
        } catch (error) {
            showError('errorMessage', 'Network error');
        } finally {
            setLoading('registerBtn', false);
        }
    });
}

// Dashboard
if (window.location.pathname.includes('dashboard.html')) {
    const pageSections = Array.from(document.querySelectorAll('[data-page-section]'));
    const navButtons = Array.from(document.querySelectorAll('[data-section-nav]'));

    function showDashboardSection(sectionId) {
        pageSections.forEach((section) => {
            section.classList.toggle('hidden', section.id !== sectionId);
        });

        navButtons.forEach((button) => {
            const isActive = button.dataset.sectionNav === sectionId;
            button.classList.toggle('bg-slate-900', isActive);
            button.classList.toggle('text-white', isActive);
            button.classList.toggle('text-slate-200', isActive);
            button.classList.toggle('text-slate-300', !isActive);
        });

        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    navButtons.forEach((button) => {
        button.addEventListener('click', () => {
            showDashboardSection(button.dataset.sectionNav);
        });
    });

    showDashboardSection('dashboard-section');
    if (!getToken()) {
        window.location.href = 'login.html';
    }


    // Logout
    document.getElementById('logoutBtn').addEventListener('click', () => {
        clearToken();
        window.location.href = 'login.html';
    });

    // Upload
    document.getElementById('uploadBtn').dataset.originalText = 'Upload';
    document.getElementById('uploadForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        hideError('uploadMessage');
        setLoading('uploadBtn', true);

        const fileInput = document.getElementById('file');
        const file = fileInput.files[0];

        // Validate file selection
        if (!file) {
            showError('uploadMessage', '❌ Please select a file to upload.');
            setLoading('uploadBtn', false);
            return;
        }

        // Validate file type
        const allowedTypes = ['text/csv', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
        if (!allowedTypes.includes(file.type) && !file.name.toLowerCase().endsWith('.csv') && !file.name.toLowerCase().endsWith('.xlsx')) {
            showError('uploadMessage', '❌ Please select a valid CSV or Excel file.');
            setLoading('uploadBtn', false);
            return;
        }

        // Validate file size (max 10MB)
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (file.size > maxSize) {
            showError('uploadMessage', '❌ File size must be less than 10MB.');
            setLoading('uploadBtn', false);
            return;
        }

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch(`${API_BASE}/api/v1/datasets/upload`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${getToken()}` },
                body: formData
            });

            if (response.ok) {
                const data = await response.json();
                currentDatasetId = data.id;
                showDashboardSection('upload-section');
                showSuccess('uploadMessage', '✅ Dataset uploaded successfully! You can now analyze it.');
            } else {
                const errorData = await response.json();
                showError('uploadMessage', `❌ Upload failed: ${errorData.detail || 'Unknown error'}`);
            }
        } catch (error) {
            showError('uploadMessage', '❌ Network error during upload. Please try again.');
        } finally {
            setLoading('uploadBtn', false);
        }
    });

    // Analyze
    document.getElementById('analyzeBtn').addEventListener('click', async () => {
        if (!currentDatasetId) {
            showError('uploadMessage', '❌ Please upload a dataset first before analyzing.');
            return;
        }

        if (!getToken()) {
            showError('uploadMessage', '❌ Please login first.');
            return;
        }

        hideError('uploadMessage');
        setLoading('analyzeBtn', true);

        try {
            const response = await fetch(`${API_BASE}/api/v1/analyze/${currentDatasetId}/summary`, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            });

            if (response.ok) {
                const data = await response.json();
                displayAnalysisResults(data);
                showDashboardSection('insights-section');
                showSuccess('uploadMessage', '✅ Analysis completed successfully!');
            } else {
                const errorData = await response.json();
                showError('uploadMessage', errorData.detail || 'Analysis failed');
            }
        } catch (error) {
            showError('uploadMessage', 'Network error during analysis. Check console for details.');
        } finally {
            setLoading('analyzeBtn', false);
        }
    });

    // Load Charts
    async function loadCharts(datasetId) {
        // Assuming backend has endpoints for charts, e.g., /visualization/bar/{datasetId}
        const chartTypes = ['bar', 'line', 'pie'];
        const container = document.getElementById('chartsContainer');
        container.innerHTML = '';
        for (const type of chartTypes) {
            try {
                const response = await fetch(`${API_BASE}/api/v1/visualization/${type}/${datasetId}`, {
                    headers: { 'Authorization': `Bearer ${getToken()}` }
                });
                if (response.ok) {
                    const img = document.createElement('img');
                    img.src = URL.createObjectURL(await response.blob());
                    img.className = 'w-full mb-4';
                    container.appendChild(img);
                }
            } catch (error) {
                console.error(`Failed to load ${type} chart`);
            }
        }
    }

    // Display Analysis Results
    function displayAnalysisResults(data) {
        console.log('Displaying analysis results:', data);

        if (!data || !data.summary) {
            console.error('Invalid analysis response:', data);
            showError('uploadMessage', '❌ Invalid analysis response from server');
            return;
        }

        try {
            // Store analysis data for report generation
            currentAnalysisData = data;
            
            const { summary, charts = [], insights = [] } = data;

            // Show download report button
            const downloadBtn = document.getElementById('downloadReportBtn');
            if (downloadBtn) {
                downloadBtn.classList.remove('hidden');
            }

            // Update summary cards
            const totalRowsEl = document.getElementById('totalRows');
            const totalColumnsEl = document.getElementById('totalColumns');
            const memoryUsageEl = document.getElementById('memoryUsage');
            const summaryCardsEl = document.getElementById('summaryCards');

            if (totalRowsEl && totalColumnsEl && memoryUsageEl && summaryCardsEl) {
                totalRowsEl.textContent = summary.total_rows?.toLocaleString() || '0';
                totalColumnsEl.textContent = summary.total_columns || '0';
                memoryUsageEl.textContent = summary.memory_usage_mb?.toFixed(2) || '0';
                summaryCardsEl.classList.remove('hidden');
                console.log('Summary cards updated');
            }

            // Update column information
            const columnTagsEl = document.getElementById('columnTags');
            const columnInfoEl = document.getElementById('columnInfo');

            if (columnTagsEl && summary.column_names && summary.column_names.length > 0) {
                columnTagsEl.innerHTML = '';
                summary.column_names.forEach(col => {
                    const tag = document.createElement('span');
                    tag.className = 'bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-sm';
                    tag.textContent = col;
                    columnTagsEl.appendChild(tag);
                });
                console.log('Column tags updated');
            }

            if (columnInfoEl) {
                columnInfoEl.classList.remove('hidden');
            }

            // Update data types table
            const dataTypesBodyEl = document.getElementById('dataTypesBody');
            if (dataTypesBodyEl && summary.column_names && summary.data_types) {
                dataTypesBodyEl.innerHTML = '';
                summary.column_names.forEach(col => {
                    const row = document.createElement('tr');
                    row.innerHTML = `
                        <td class="border border-gray-300 px-4 py-2">${col}</td>
                        <td class="border border-gray-300 px-4 py-2">${summary.data_types[col] || 'Unknown'}</td>
                    `;
                    dataTypesBodyEl.appendChild(row);
                });
                console.log('Data types table updated');
            }

            // Update insights
            const insightsListEl = document.getElementById('insightsList');
            const insightsSectionEl = document.getElementById('insightsSection');

            if (insightsListEl) {
                insightsListEl.innerHTML = '';
                if (insights && insights.length > 0) {
                    insights.forEach(insight => {
                        const item = document.createElement('div');
                        item.className = 'bg-gray-50 p-3 rounded-lg';
                        item.textContent = insight;
                        insightsListEl.appendChild(item);
                    });
                    console.log('Insights updated with', insights.length, 'items');
                } else {
                    const item = document.createElement('div');
                    item.className = 'bg-gray-50 p-3 rounded-lg';
                    item.textContent = 'No insights available for this dataset.';
                    insightsListEl.appendChild(item);
                    console.log('No insights available');
                }
            }

            if (insightsSectionEl) {
                insightsSectionEl.classList.remove('hidden');
            }

            // Display insights
            displayInsights(insights);

            // Populate chart controls
            populateChartControls(summary);

            // Display charts
            displayCharts(charts);

            console.log('Analysis results displayed successfully');

        } catch (error) {
            console.error('Error displaying analysis results:', error);
            showError('uploadMessage', '❌ Error displaying analysis results');
        }
    }

    // Populate Chart Controls

    function updateChartControlOptions() {
        const xColumnSelect = document.getElementById('xColumn');
        const yColumnSelect = document.getElementById('yColumn');
        const chartTypeSelect = document.getElementById('chartType');
        const xColumnLabel = document.getElementById('xColumnLabel');
        const yColumnLabel = document.getElementById('yColumnLabel');

        if (!chartControlSummary || !xColumnSelect || !yColumnSelect || !chartTypeSelect || !xColumnLabel || !yColumnLabel) {
            return;
        }

        const chartType = chartTypeSelect.value;
        const columnNames = chartControlSummary.column_names || [];
        const dataTypes = chartControlSummary.data_types || {};
        const numericColumns = columnNames.filter(col => {
            const dtype = (dataTypes[col] || '').toLowerCase();
            return dtype.includes('int') || dtype.includes('float') || dtype.includes('number');
        });
        const categoricalColumns = columnNames.filter(col => !numericColumns.includes(col));

        if (chartType === 'pie') {
            xColumnLabel.textContent = 'Category Column';
            yColumnLabel.textContent = 'Value Column';
        } else if (chartType === 'line') {
            xColumnLabel.textContent = 'X Axis';
            yColumnLabel.textContent = 'Y Series';
        } else {
            xColumnLabel.textContent = 'X Column';
            yColumnLabel.textContent = 'Y Column';
        }

        const xOptions = chartType === 'pie' || chartType === 'bar' ? categoricalColumns : columnNames;
        const yOptions = chartType === 'pie' || chartType === 'line' || chartType === 'bar' ? numericColumns : columnNames;

        xColumnSelect.innerHTML = `<option value="">Select ${xColumnLabel.textContent}</option>`;
        yColumnSelect.innerHTML = `<option value="">Select ${yColumnLabel.textContent}</option>`;

        xOptions.forEach(col => {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = col;
            xColumnSelect.appendChild(option);
        });

        yOptions.forEach(col => {
            const option = document.createElement('option');
            option.value = col;
            option.textContent = col;
            yColumnSelect.appendChild(option);
        });
    }

    function populateChartControls(summary) {
        const xColumnSelect = document.getElementById('xColumn');
        const yColumnSelect = document.getElementById('yColumn');
        const chartTypeSelect = document.getElementById('chartType');

        if (!xColumnSelect || !yColumnSelect || !chartTypeSelect) {
            console.warn('Chart control elements not found');
            return;
        }

        chartControlSummary = summary;
        updateChartControlOptions();
        chartTypeSelect.onchange = updateChartControlOptions;

        document.getElementById('chartControls').classList.remove('hidden');
    }

    // Generate Custom Chart
    document.getElementById('generateChartBtn').addEventListener('click', async () => {
        hideError('chartMessage');
        const chartType = document.getElementById('chartType').value;
        const xColumn = document.getElementById('xColumn').value;
        const yColumn = document.getElementById('yColumn').value;

        const validationMessage = validateCustomChartSelection(chartType, xColumn, yColumn);
        if (validationMessage) {
            showError('chartMessage', validationMessage);
            return;
        }

        setLoading('generateChartBtn', true);

        try {
            const params = new URLSearchParams();
            params.set('x_column', xColumn);
            if (chartType === 'line') {
                params.append('y_columns', yColumn);
            } else {
                params.set('y_column', yColumn);
            }

            const response = await fetch(`${API_BASE}/api/v1/visualize/${currentDatasetId}/${chartType}?${params.toString()}`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${getToken()}` }
            });

            if (response.ok) {
                const data = await response.json();
                // Add the new chart to the display
                const chartDiv = document.createElement('div');
                chartDiv.className = 'bg-gray-50 p-4 rounded-xl border border-slate-200 shadow-sm';
                const explanation = generateChartExplanation(chartType, xColumn, yColumn);
                // data.file_path is now in format /charts/{filename}, so we can use it directly with API_BASE
                chartDiv.innerHTML = `
                    <h4 class="font-semibold mb-3">Custom ${chartType.charAt(0).toUpperCase() + chartType.slice(1)} Chart</h4>
                    <div class="overflow-hidden rounded-xl border border-slate-200 bg-white">
                        <iframe src="${API_BASE}${data.file_path}" title="Custom Chart" class="w-full h-[480px] border-0"></iframe>
                    </div>
                    <div class="mt-3 p-3 bg-blue-50 rounded border-l-4 border-blue-500">
                        <p class="text-sm text-blue-800"><strong>About this chart:</strong> ${explanation}</p>
                    </div>
                `;
                document.getElementById('chartsContainer').appendChild(chartDiv);
                showDashboardSection('charts-section');
                showSuccess('chartMessage', 'Custom chart generated successfully!');
            } else {
                let message = 'Failed to generate chart';
                try {
                    const error = await response.json();
                    message = error.detail || message;
                } catch (_) {
                    message = `Failed to generate chart (${response.status})`;
                }
                showError('chartMessage', message);
            }
        } catch (error) {
            showError('chartMessage', error.message || 'Network error while generating chart');
        } finally {
            setLoading('generateChartBtn', false);
        }
    });

    // Display Charts
    function displayCharts(chartPaths) {
        const container = document.getElementById('chartsContainer');
        container.innerHTML = '';

        if (chartPaths.length === 0) {
            container.innerHTML = '<p class="text-gray-500">No charts available for this dataset.</p>';
            return;
        }

        const chartDescriptions = {
            'bar': 'Shows distribution and comparison of values across categories.',
            'line': 'Displays trends and changes in data over a sequence.',
            'pie': 'Represents proportions and percentages of a whole.',
            'scatter': 'Reveals relationships and correlations between variables.',
            'histogram': 'Shows frequency distribution of data in bins.'
        };

        chartPaths.forEach((chartPath) => {
            const chartDiv = document.createElement('div');
            chartDiv.className = 'bg-gray-50 p-4 rounded-xl border border-slate-200 shadow-sm';

            const filename = chartPath.split('/').pop();
            let chartType = 'chart';
            if (filename.includes('bar')) chartType = 'bar';
            else if (filename.includes('line')) chartType = 'line';
            else if (filename.includes('pie')) chartType = 'pie';
            else if (filename.includes('scatter')) chartType = 'scatter';
            else if (filename.includes('histogram')) chartType = 'histogram';

            const description = chartDescriptions[chartType] || 'This chart provides visual insights into your data.';
            const lowerPath = chartPath.toLowerCase();
            const isImage = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'].some(ext => lowerPath.endsWith(ext));
            const mediaMarkup = isImage
                ? `<div class="flex items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-white p-3 min-h-[420px]">
                        <img src="${API_BASE}${chartPath}" alt="${chartType} chart" class="max-h-[560px] w-full object-contain" loading="lazy"
                             onerror="this.outerHTML='<div class=&quot;text-gray-500 p-4&quot;>Chart could not be loaded</div>'">
                   </div>`
                : `<div class="overflow-hidden rounded-xl border border-slate-200 bg-white">
                        <iframe src="${API_BASE}${chartPath}" title="Chart" class="w-full h-[480px] border-0"
                                onerror="this.outerHTML='<div class=&quot;text-gray-500 p-4&quot;>Chart could not be loaded</div>'"></iframe>
                   </div>`;

            chartDiv.innerHTML = `
                <h4 class="font-semibold mb-3 capitalize">${chartType} Chart</h4>
                ${mediaMarkup}
                <div class="mt-3 p-3 bg-green-50 rounded border-l-4 border-green-500">
                    <p class="text-sm text-green-800"><strong>About this chart:</strong> ${description}</p>
                </div>
            `;
            container.appendChild(chartDiv);
        });
    }

    // Display Insights
    function displayInsights(insights) {
        const container = document.getElementById('insightsList');
        if (!container) {
            console.warn('Insights container not found');
            return;
        }

        container.innerHTML = '';

        if (!insights || insights.length === 0) {
            container.innerHTML = '<p class="text-gray-500">No insights available</p>';
            return;
        }

        insights.forEach(insight => {
            const insightDiv = document.createElement('div');
            insightDiv.className = 'bg-blue-50 p-3 rounded-lg border-l-4 border-blue-500';
            insightDiv.innerHTML = `
                <div class="text-sm text-blue-800">${insight}</div>
            `;
            container.appendChild(insightDiv);
        });
    }

    // AI Query
    document.getElementById('askBtn').addEventListener('click', async () => {
        showDashboardSection('ai-query-section');
        const query = document.getElementById('queryInput').value.trim();
        const aiResponseEl = document.getElementById('aiResponse');
        const aiResponseTextEl = document.getElementById('aiResponseText');
        const aiResponseSourceEl = document.getElementById('aiResponseSource');
        aiResponseEl.classList.remove('hidden');

        if (!query) {
            aiResponseSourceEl.textContent = 'Dataset assistant';
            aiResponseTextEl.textContent = 'Please enter a question.';
            return;
        }

        if (!currentDatasetId) {
            aiResponseSourceEl.textContent = 'Dataset assistant';
            aiResponseTextEl.textContent = 'Please upload and analyze a dataset first.';
            return;
        }

        aiResponseSourceEl.textContent = 'Thinking';
        aiResponseTextEl.textContent = 'Checking the uploaded dataset...';

        try {
            const response = await fetch(`${API_BASE}/api/v1/ai/ask`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${getToken()}`
                },
                body: JSON.stringify({
                    question: query,
                    dataset_id: currentDatasetId,
                    use_ai_api: true
                })
            });

            const data = await response.json();
            if (response.ok) {
                aiResponseSourceEl.textContent = data.method === 'ai' ? 'OpenAI + dataset context' : 'Dataset assistant';
                aiResponseTextEl.textContent = data.response || 'No response returned.';
            } else {
                aiResponseSourceEl.textContent = 'Request error';
                aiResponseTextEl.textContent = data.detail || 'Failed to get response';
            }
        } catch (error) {
            aiResponseSourceEl.textContent = 'Network error';
            aiResponseTextEl.textContent = 'Could not reach the server. Please try again.';
        }
    });

    // Download Report
    document.getElementById('downloadReportBtn').addEventListener('click', async () => {
        if (!currentDatasetId || !currentAnalysisData) {
            showError('uploadMessage', 'No analysis data available. Please analyze a dataset first.');
            return;
        }

        setLoading('downloadReportBtn', true);

        try {
            const response = await fetch(`${API_BASE}/api/v1/analyze/${currentDatasetId}/report`, {
                headers: { 'Authorization': `Bearer ${getToken()}` }
            });

            if (response.ok) {
                // Get the blob and create download link
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `data_analysis_report_${currentDatasetId}.pdf`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);
                showSuccess('uploadMessage', '✅ Report downloaded successfully!');
            } else {
                const errorData = await response.json();
                showError('uploadMessage', errorData.detail || 'Failed to generate report');
            }
        } catch (error) {
            showError('uploadMessage', 'Error downloading report: ' + error.message);
        } finally {
            setLoading('downloadReportBtn', false);
        }
    });
}


