import mongoose from 'mongoose';

const testAttemptSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', index: true },
  date: { type: Date, default: Date.now },
  score: { type: Number, required: true },
  total: { type: Number, required: true },
  percentage: { type: Number, required: true }
}, { timestamps: true });

export default mongoose.model('TestAttempt', testAttemptSchema);
