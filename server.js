const express = require('express');
const bodyParser = require('body-parser');
const uuid = require('uuid');
const app = express();
const PORT = process.env.PORT || 3000;

// Set EJS as view engine
app.set('view engine', 'ejs');
app.use(bodyParser.json());
app.use(bodyParser.urlencoded({ extended: true }));
app.use(express.static('public'));

// --- In-memory "database" of similar projects ---
// In production, this would be a real database (PostgreSQL, MongoDB, etc.)
const projectDatabase = [
  // { id, title, category, durationHours, teamSize, hourlyRate, infrastructureCost, cloudServicesCost, profitMargin, totalCost, description }
  {
    id: '1',
    title: 'وب‌سایتEmpresa',
    category: 'وب‌سایت Company',
    durationHours: 120,
    teamSize: 3,
    hourlyRate: 25000,
    infrastructureCost: 5000000,
    cloudServicesCost: 2000000,
    profitMargin: 0.2,
    totalCost: 0, // calculated later
    description: 'wesite for small business with 5 pages'
  },
  {
    id: '2',
    title: 'ایجابندی موبایل',
    category: 'اپلیکیشن موبایل',
    durationHours: 200,
    teamSize: 4,
    hourlyRate: 30000,
    infrastructureCost: 10000000,
    cloudServicesCost: 5000000,
    profitMargin: 0.25,
    totalCost: 0,
    description: 'Mobile app with user auth and database'
  },
  {
    id: '3',
    title: 'سیستم داخلیCompany',
    category: 'سیستم داخلی',
    durationHours: 150,
    teamSize: 3,
    hourlyRate: 28000,
    infrastructureCost: 3000000,
    cloudServicesCost: 1500000,
    profitMargin: 0.2,
    totalCost: 0,
    description: 'Internal management system'
  }
];

// Calculate total cost for a project entry
function calculateProjectCost(entry) {
  const laborCost = entry.durationHours * entry.teamSize * entry.hourlyRate;
  const totalBeforeProfit = laborCost + entry.infrastructureCost + entry.cloudServicesCost;
  const profitAmount = totalBeforeProfit * entry.profitMargin;
  entry.totalCost = Math.round(totalBeforeProfit + profitAmount);
  return entry.totalCost;
}

// Calculate costs for all entries on init
projectDatabase.forEach(calculateProjectCost);

// --- Routes ---

// Landing page
app.get('/', (req, res) => {
  res.render('landing', { title: 'استشاره قیمت‌گذاری پروژه' });
});

// Support page
app.get('/support', (req, res) => {
  res.render('support', { title: 'حمایت و پشتیبانی' });
});

// Project estimation form page
app.get('/estimate', (req, res) => {
  res.render('estimate', { title: 'محاسبه قیمت پروژه', projects: projectDatabase });
});

// API: Calculate project price
app.post('/api/calculate', (req, res) => {
  try {
    const {
      projectTitle,
      category,
      durationHours,
      teamSize,
      hourlyRate,
      infrastructureCost,
      cloudServicesCost,
      profitMargin
    } = req.body;

    // Validate inputs
    if (!projectTitle || !category || !durationHours || !teamSize || !hourlyRate) {
      return res.status(400).json({ error: 'لطفاً تمام فیلدهای ضروری را پر کنید' });
    }

    const newProject = {
      id: uuid.v4(),
      title: projectTitle,
      category: category || '项目未分类',
      durationHours: parseInt(durationHours),
      teamSize: parseInt(teamSize),
      hourlyRate: parseInt(hourlyRate),
      infrastructureCost: infrastructureCost ? parseInt(infrastructureCost) : 0,
      cloudServicesCost: cloudServicesCost ? parseInt(cloudServicesCost) : 0,
      profitMargin: profitMargin ? parseFloat(profitMargin) : 0.2,
      totalCost: 0
    };

    calculateProjectCost(newProject);

    // Find similar projects for reference
    const similarProjects = projectDatabase
      .filter(p => p.category === newProject.category)
      .map(p => ({
        title: p.title,
        totalCost: p.totalCost,
        durationHours: p.durationHours
      }));

    res.json({
      success: true,
      project: newProject,
      similarProjects: similarProjects.length > 0 ? similarProjects : [{ title: 'مثال مشابهی یافت نشد', totalCost: 0, durationHours: 0 }],
      message: 'محاسبه موفقیت‌آمیز بود'
    });
  } catch (error) {
    console.error('Error calculating project cost:', error);
    res.status(500).json({ error: 'خطا در محاسبه هزینه' });
  }
});

// Get all stored projects for reference
app.get('/api/projects', (req, res) => {
  res.json(projectDatabase);
});

// Start server
app.listen(PORT, () => {
  console.log(`🖥️  سرور قیمت‌دهی running در پورت ${PORT}`);
  console.log('🔷 alkalmazás(App) برای محاسبه قیمت پروژه آماده');
});