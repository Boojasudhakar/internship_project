import mongoose from 'mongoose';

const userSchema = new mongoose.Schema({
  firstName: { type: String, required: true },
  lastName: { type: String, required: true },
  email: { type: String, required: true, unique: true, index: true },
  mobile: { type: String },
  passwordHash: { type: String, required: true },
  location: { type: String },
  resumeData: { type: String },
  resumeName: { type: String },
  extractedSkills: { type: [String], default: [] }
}, { timestamps: true });

export default mongoose.model('User', userSchema);
