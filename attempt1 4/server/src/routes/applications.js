import express from 'express';
import Application from '../models/Application.js';
import { auth } from '../middleware/auth.js';

const router = express.Router();

router.post('/', auth, async (req, res) => {
  const { company } = req.body;
  if (!company) return res.status(400).json({ error: 'Missing company' });
  const existing = await Application.findOne({ userId: req.user.id, company });
  if (existing) return res.json({ ok: true, application: existing });
  const application = await Application.create({ userId: req.user.id, company, status: 'Applied' });
  res.json({ ok: true, application });
});

router.get('/me', auth, async (req, res) => {
  const items = await Application.find({ userId: req.user.id }).sort({ createdAt: -1 });
  res.json({ items });
});

export default router;
