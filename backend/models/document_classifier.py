import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
from typing import Dict, Tuple
import logging

logger = logging.getLogger(__name__)


class DocumentClassifier:
    """
    CNN-based document classifier using ResNet50 transfer learning
    Classifies documents into: Aadhaar, Passport, Driver's License
    """
    
    DOCUMENT_CLASSES = {
        0: 'aadhaar',
        1: 'passport',
        2: 'drivers_license',
        3: 'unknown'
    }
    
    def __init__(self, model_path: str = None):
        """
        Initialize the document classifier
        
        Args:
            model_path: Path to pre-trained model weights
        """
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = self._build_model()
        
        if model_path:
            self.load_model(model_path)
        
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
        
        logger.info(f"DocumentClassifier initialized on {self.device}")
    
    def _build_model(self) -> nn.Module:
        """Build ResNet50-based classifier"""
        # Load pre-trained ResNet50
        model = models.resnet50(pretrained=True)
        
        # Freeze early layers
        for param in list(model.parameters())[:-20]:
            param.requires_grad = False
        
        # Replace final layer for 4-class classification
        num_features = model.fc.in_features
        model.fc = nn.Sequential(
            nn.Dropout(0.5),
            nn.Linear(num_features, 512),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(512, 4)
        )
        
        model = model.to(self.device)
        model.eval()
        
        return model
    
    def load_model(self, model_path: str):
        """Load pre-trained model weights"""
        try:
            self.model.load_state_dict(torch.load(model_path, map_location=self.device))
            logger.info(f"Model loaded from {model_path}")
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            raise
    
    def save_model(self, model_path: str):
        """Save model weights"""
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Model saved to {model_path}")
    
    def preprocess_image(self, image: Image.Image) -> torch.Tensor:
        """
        Preprocess image for model input
        
        Args:
            image: PIL Image
            
        Returns:
            Preprocessed tensor
        """
        # Convert to RGB if needed
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # Apply transforms
        tensor = self.transform(image)
        tensor = tensor.unsqueeze(0)  # Add batch dimension
        
        return tensor.to(self.device)
    
    def classify(self, image: Image.Image) -> Dict:
        """
        Classify document type
        
        Args:
            image: PIL Image of document
            
        Returns:
            Dictionary with classification results:
            {
                'document_type': str,
                'confidence': float,
                'all_scores': Dict[str, float]
            }
        """
        try:
            # Preprocess image
            input_tensor = self.preprocess_image(image)
            
            # Get predictions
            with torch.no_grad():
                outputs = self.model(input_tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
                confidence, predicted_class = torch.max(probabilities, 1)
            
            # Get class name
            class_idx = predicted_class.item()
            document_type = self.DOCUMENT_CLASSES[class_idx]
            confidence_score = confidence.item()
            
            # Get all class scores
            all_scores = {
                self.DOCUMENT_CLASSES[i]: probabilities[0][i].item()
                for i in range(len(self.DOCUMENT_CLASSES))
            }
            
            result = {
                'document_type': document_type,
                'confidence': round(confidence_score, 4),
                'all_scores': {k: round(v, 4) for k, v in all_scores.items()},
                'is_confident': confidence_score > 0.75
            }
            
            logger.info(f"Classified as {document_type} with confidence {confidence_score:.2f}")
            
            return result
            
        except Exception as e:
            logger.error(f"Classification error: {str(e)}")
            raise
    
    def classify_batch(self, images: list) -> list:
        """
        Classify multiple documents
        
        Args:
            images: List of PIL Images
            
        Returns:
            List of classification results
        """
        results = []
        for img in images:
            result = self.classify(img)
            results.append(result)
        
        return results
    
    def train(self, train_loader, val_loader, epochs: int = 10, lr: float = 0.001):
        """
        Train the classifier
        
        Args:
            train_loader: PyTorch DataLoader for training data
            val_loader: PyTorch DataLoader for validation data
            epochs: Number of training epochs
            lr: Learning rate
        """
        self.model.train()
        
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(
            filter(lambda p: p.requires_grad, self.model.parameters()),
            lr=lr
        )
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer, mode='min', patience=2, factor=0.5
        )
        
        best_val_loss = float('inf')
        
        for epoch in range(epochs):
            # Training phase
            train_loss = 0.0
            train_correct = 0
            train_total = 0
            
            for inputs, labels in train_loader:
                inputs, labels = inputs.to(self.device), labels.to(self.device)
                
                optimizer.zero_grad()
                outputs = self.model(inputs)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
                
                train_loss += loss.item()
                _, predicted = torch.max(outputs, 1)
                train_total += labels.size(0)
                train_correct += (predicted == labels).sum().item()
            
            train_accuracy = 100 * train_correct / train_total
            avg_train_loss = train_loss / len(train_loader)
            
            # Validation phase
            val_loss, val_accuracy = self._validate(val_loader, criterion)
            
            # Learning rate scheduling
            scheduler.step(val_loss)
            
            logger.info(
                f"Epoch {epoch+1}/{epochs} - "
                f"Train Loss: {avg_train_loss:.4f}, Train Acc: {train_accuracy:.2f}% - "
                f"Val Loss: {val_loss:.4f}, Val Acc: {val_accuracy:.2f}%"
            )
            
            # Save best model
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                self.save_model('models/best_document_classifier.pth')
                logger.info("Best model saved!")
        
        self.model.eval()
    
    def _validate(self, val_loader, criterion) -> Tuple[float, float]:
        """Validate the model"""
        self.model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        
        with torch.no_grad():
            for inputs, labels in val_loader:
                inputs, labels = inputs.to(self.device), labels.to(self.device)
                
                outputs = self.model(inputs)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = torch.max(outputs, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()
        
        val_accuracy = 100 * val_correct / val_total
        avg_val_loss = val_loss / len(val_loader)
        
        self.model.train()
        return avg_val_loss, val_accuracy


# Singleton instance
_classifier_instance = None

def get_classifier(model_path: str = None) -> DocumentClassifier:
    """Get or create DocumentClassifier singleton instance"""
    global _classifier_instance
    if _classifier_instance is None:
        _classifier_instance = DocumentClassifier(model_path)
    return _classifier_instance
