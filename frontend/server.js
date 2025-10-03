const express = require('express');
const dotenv = require('dotenv');
const path = require('path');

// Load bien moi truong
dotenv.config();

const app = express();
const PORT = process.env.PORT || 3000;

// Thiet lap view engine la EJS
app.set('view engine', 'ejs');
app.set('views', path.join(__dirname, 'views'));

// Phuc vu cac file tinh tu thu muc 'public'
app.use(express.static(path.join(__dirname, 'public')));

// Route chinh de hien thi dashboard
app.get('/', (req, res) => {
    // Du lieu mau, sau nay se duoc thay the bang viec goi API den backend
    const sampleData = {
        newPostsCount: 0,
        posts: []
    };
    res.render('dashboard', { data: sampleData });
});

app.listen(PORT, () => {
    console.log(`Frontend server is running on http://localhost:${PORT}`);
});