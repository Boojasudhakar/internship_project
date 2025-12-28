import express from 'express';
import multer from 'multer';
import User from '../models/User.js';
import { auth } from '../middleware/auth.js';

const router = express.Router();
const upload = multer({ storage: multer.memoryStorage(), limits: { fileSize: 8 * 1024 * 1024 } });

// Get my profile
router.get('/me', auth, async (req, res) => {
  const user = await User.findById(req.user.id);
  if (!user) return res.status(404).json({ error: 'Not found' });
  res.json({
    id: user._id,
    firstName: user.firstName,
    lastName: user.lastName,
    email: user.email,
    mobile: user.mobile,
    location: user.location,
    resumeName: user.resumeName,
    extractedSkills: user.extractedSkills
  });
});

// Update profile basic fields
router.put('/me', auth, async (req, res) => {
  const { firstName, lastName, mobile, location, extractedSkills } = req.body;
  const user = await User.findByIdAndUpdate(
    req.user.id,
    { $set: { firstName, lastName, mobile, location, extractedSkills } },
    { new: true }
  );
  res.json({ ok: true, user });
});

// Upload or update resume (accept base64 or file)
router.post('/me/resume', auth, upload.single('resume'), async (req, res) => {
  const user = await User.findById(req.user.id);
  if (!user) return res.status(404).json({ error: 'Not found' });
  if (req.file) {
    const base64 = `data:${req.file.mimetype};base64,${req.file.buffer.toString('base64')}`;
    user.resumeData = base64;
    user.resumeName = req.file.originalname;
  } else if (req.body.resumeData && req.body.resumeName) {
    user.resumeData = req.body.resumeData;
    user.resumeName = req.body.resumeName;
  } else {
    return res.status(400).json({ error: 'No resume provided' });
  }
  await user.save();
  res.json({ ok: true });
});

export default router;
