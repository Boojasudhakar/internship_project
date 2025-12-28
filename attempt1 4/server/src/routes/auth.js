import express from 'express';
import bcrypt from 'bcryptjs';
import User from '../models/User.js';
import OtpToken from '../models/OtpToken.js';
import { signToken } from '../middleware/auth.js';

const router = express.Router();

router.post('/register', async (req, res) => {
  try {
    const { firstName, lastName, email, password } = req.body;
    if (!firstName || !lastName || !email || !password) return res.status(400).json({ error: 'Missing fields' });
    const exists = await User.findOne({ email });
    if (exists) return res.status(400).json({ error: 'Email already registered' });
    const passwordHash = await bcrypt.hash(password, 10);
    const user = await User.create({ firstName, lastName, email, passwordHash });
    const token = signToken(user._id.toString());
    res.json({ token, user: { id: user._id, firstName, lastName, email } });
  } catch (e) { res.status(500).json({ error: 'Server error' }); }
});

router.post('/login', async (req, res) => {
  try {
    const { email, password } = req.body;
    const user = await User.findOne({ email });
    if (!user) return res.status(400).json({ error: 'Invalid credentials' });
    const ok = await bcrypt.compare(password, user.passwordHash);
    if (!ok) return res.status(400).json({ error: 'Invalid credentials' });
    const token = signToken(user._id.toString());
    res.json({ token, user: { id: user._id, firstName: user.firstName, lastName: user.lastName, email: user.email } });
  } catch (e) { res.status(500).json({ error: 'Server error' }); }
});

// Request OTP for password reset
router.post('/request-otp', async (req, res) => {
  try {
    const { email } = req.body;
    const user = await User.findOne({ email });
    if (!user) return res.status(404).json({ error: 'Email not found' });
    const code = String(Math.floor(100000 + Math.random() * 900000));
    const expiresAt = new Date(Date.now() + 5 * 60 * 1000);
    await OtpToken.create({ email, code, expiresAt });
    // Send via EmailJS or your email provider on the client side
    res.json({ ok: true });
  } catch (e) { res.status(500).json({ error: 'Server error' }); }
});

// Verify OTP
router.post('/verify-otp', async (req, res) => {
  try {
    const { email, code } = req.body;
    const rec = await OtpToken.findOne({ email }).sort({ createdAt: -1 });
    if (!rec) return res.status(400).json({ error: 'No OTP found' });
    if (rec.used) return res.status(400).json({ error: 'OTP already used' });
    if (rec.expiresAt < new Date()) return res.status(400).json({ error: 'OTP expired' });
    if (rec.code !== code) return res.status(400).json({ error: 'Invalid OTP' });
    rec.used = true; await rec.save();
    res.json({ ok: true });
  } catch (e) { res.status(500).json({ error: 'Server error' }); }
});

// Reset password after OTP verification (server-side)
router.post('/reset-password', async (req, res) => {
  try {
    const { email, newPassword } = req.body;
    const user = await User.findOne({ email });
    if (!user) return res.status(404).json({ error: 'User not found' });
    user.passwordHash = await bcrypt.hash(newPassword, 10);
    await user.save();
    res.json({ ok: true });
  } catch (e) { res.status(500).json({ error: 'Server error' }); }
});

export default router;
