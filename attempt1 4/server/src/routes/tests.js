import express from 'express';
import TestAttempt from '../models/TestAttempt.js';
import { auth } from '../middleware/auth.js';

const router = express.Router();

// Create attempt
router.post('/', auth, async (req, res) => {
  const { score, total, percentage, date } = req.body;
  if (score == null || total == null || percentage == null) return res.status(400).json({ error: 'Missing fields' });
  const attempt = await TestAttempt.create({ userId: req.user.id, score, total, percentage, date: date ? new Date(date) : new Date() });
  res.json({ ok: true, attempt });
});

// List my attempts
router.get('/me', auth, async (req, res) => {
  const items = await TestAttempt.find({ userId: req.user.id }).sort({ createdAt: 1 });
  res.json({ items });
});

export default router;
