import { useState } from 'react';
import { createListing } from '../ApiClient';

/**
 * Upload form component for creating marketplace listings.
 */
export default function UploadForm({ onJobCreated }) {
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [description, setDescription] = useState('');
  const [price, setPrice] = useState('');
  const [platforms, setPlatforms] = useState({ ebay: true, vinted: true });
  const [dryRun, setDryRun] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setImage(file);
      
      // Create preview
      const reader = new FileReader();
      reader.onloadend = () => {
        setImagePreview(reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handlePlatformToggle = (platform) => {
    setPlatforms(prev => ({
      ...prev,
      [platform]: !prev[platform]
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);

    // Validation
    if (!image) {
      setError('Please select an image');
      return;
    }

    if (!description || description.length < 10) {
      setError('Description must be at least 10 characters');
      return;
    }

    const priceNum = parseFloat(price);
    if (!priceNum || priceNum <= 0) {
      setError('Please enter a valid price');
      return;
    }

    const selectedPlatforms = Object.keys(platforms).filter(p => platforms[p]);
    if (selectedPlatforms.length === 0) {
      setError('Please select at least one platform');
      return;
    }

    setLoading(true);

    try {
      const result = await createListing(
        image,
        description,
        priceNum,
        selectedPlatforms,
        dryRun
      );

      // Reset form
      setImage(null);
      setImagePreview(null);
      setDescription('');
      setPrice('');
      
      // Notify parent
      onJobCreated(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg shadow-md p-6 max-w-2xl mx-auto">
      <h2 className="text-2xl font-bold mb-6 text-gray-800">Create Listing</h2>
      
      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Image Upload */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Product Image *
          </label>
          <input
            type="file"
            accept="image/*"
            onChange={handleImageChange}
            className="block w-full text-sm text-gray-500
              file:mr-4 file:py-2 file:px-4
              file:rounded-md file:border-0
              file:text-sm file:font-semibold
              file:bg-blue-50 file:text-blue-700
              hover:file:bg-blue-100
              cursor-pointer"
          />
          
          {imagePreview && (
            <div className="mt-4">
              <img
                src={imagePreview}
                alt="Preview"
                className="max-h-64 rounded-lg border-2 border-gray-200"
              />
            </div>
          )}
        </div>

        {/* Description */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Description * (min 10 characters)
          </label>
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={5}
            className="w-full px-3 py-2 border border-gray-300 rounded-md
              focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Describe your item..."
          />
          <p className="text-sm text-gray-500 mt-1">
            {description.length} characters
          </p>
        </div>

        {/* Price */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Price (€) *
          </label>
          <input
            type="number"
            step="0.01"
            min="0.01"
            value={price}
            onChange={(e) => setPrice(e.target.value)}
            className="w-full px-3 py-2 border border-gray-300 rounded-md
              focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="9.99"
          />
        </div>

        {/* Platform Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Target Platforms *
          </label>
          <div className="space-y-2">
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={platforms.ebay}
                onChange={() => handlePlatformToggle('ebay')}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 
                  border-gray-300 rounded"
              />
              <span className="ml-2 text-gray-700">eBay Kleinanzeigen</span>
            </label>
            
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={platforms.vinted}
                onChange={() => handlePlatformToggle('vinted')}
                className="h-4 w-4 text-blue-600 focus:ring-blue-500 
                  border-gray-300 rounded"
              />
              <span className="ml-2 text-gray-700">Vinted</span>
            </label>
          </div>
        </div>

        {/* Dry Run Toggle */}
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <label className="flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={dryRun}
              onChange={(e) => setDryRun(e.target.checked)}
              className="h-4 w-4 text-yellow-600 focus:ring-yellow-500 
                border-gray-300 rounded"
            />
            <span className="ml-2 text-gray-700 font-medium">
              Dry Run Mode
            </span>
          </label>
          <p className="text-sm text-gray-600 mt-2 ml-6">
            Fill out forms but don't submit. Use this to preview before posting live.
          </p>
        </div>

        {/* Error Message */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <p className="text-sm text-red-800">{error}</p>
          </div>
        )}

        {/* Submit Button */}
        <button
          type="submit"
          disabled={loading}
          className={`w-full py-3 px-4 rounded-md font-semibold text-white
            ${loading 
              ? 'bg-gray-400 cursor-not-allowed' 
              : 'bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-blue-500'
            }`}
        >
          {loading ? 'Creating Listing...' : (dryRun ? 'Preview Listing' : 'Create Listing')}
        </button>
      </form>
    </div>
  );
}
