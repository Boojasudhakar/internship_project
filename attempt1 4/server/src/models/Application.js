import mongoose from 'mongoose';

const applicationSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', index: true },
  company: { type: String, required: true },
  status: { type: String, default: 'Applied' }
}, { timestamps: true });

export default mongoose.model('Application', applicationSchema);
