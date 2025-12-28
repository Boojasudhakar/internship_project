import mongoose from 'mongoose';

const otpTokenSchema = new mongoose.Schema({
  email: { type: String, index: true, required: true },
  code: { type: String, required: true },
  expiresAt: { type: Date, required: true },
  used: { type: Boolean, default: false }
}, { timestamps: true });

otpTokenSchema.index({ email: 1, createdAt: -1 });

export default mongoose.model('OtpToken', otpTokenSchema);
