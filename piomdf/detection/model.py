"""
PIOMDF - Platform Independent Obfuscated Malware Detection Framework
Component 2: VGG16 Transfer Learning Detection Engine
"""

import numpy as np
from typing import Any

TARGET_SIZE = (224, 224, 3)  # VGG16 expects 3 channels

def _keras_components():
    """Import TensorFlow lazily so lightweight utilities remain testable."""
    import tensorflow as tf  # type: ignore
    from tensorflow.keras.applications import VGG16  # type: ignore
    from tensorflow.keras.layers import GlobalAveragePooling2D, Dense, Dropout  # type: ignore
    from tensorflow.keras.models import Model  # type: ignore
    from tensorflow.keras.optimizers import Adam  # type: ignore

    return tf, VGG16, GlobalAveragePooling2D, Dense, Dropout, Model, Adam


def build_vgg16_transfer_model(learning_rate: float = 1e-4) -> Any:
    """
    Builds the VGG16 transfer learning model for PIOMDF.
    Follows a 3-stage process:
    1. Load pre-trained VGG16 without top layers.
    2. Freeze the convolutional base.
    3. Append custom classification head.
    Later, the last two blocks are unfrozen for fine-tuning.
    """
    _, VGG16, GlobalAveragePooling2D, Dense, Dropout, Model, Adam = _keras_components()

    # 1. Load pre-trained VGG16
    base_model = VGG16(
        weights="imagenet", 
        include_top=False, 
        input_shape=TARGET_SIZE
    )

    # 2. Freeze the base initially
    base_model.trainable = False

    # 3. Append custom classification layers
    x = base_model.output
    x = GlobalAveragePooling2D()(x)
    x = Dense(256, activation="relu")(x)
    x = Dropout(0.5)(x)
    predictions = Dense(1, activation="sigmoid")(x)

    model = Model(inputs=base_model.input, outputs=predictions)
    
    model.compile(
        optimizer=Adam(learning_rate=learning_rate),
        loss="binary_crossentropy",
        metrics=["accuracy"]
    )
    return model

def unfreeze_last_two_blocks(model: Any) -> Any:
    """
    Selectively unfreezes the last two convolutional blocks of VGG16
    for fine-tuning, as per the PIOMDF architecture.
    """
    _, _, _, _, _, Model, Adam = _keras_components()

    # VGG16 layer names are typically like 'block5_conv1', 'block4_conv1', etc.
    # The base model is the first layer of the functional model if nested,
    # or we can iterate through layers by name.
    
    # Enable training on the whole model but freeze early layers
    model.trainable = True
    
    for layer in model.layers:
        if isinstance(layer, Model):
            layer.trainable = True
            for inner_layer in layer.layers:
                if inner_layer.name.startswith("block5") or inner_layer.name.startswith("block4"):
                    inner_layer.trainable = True
                else:
                    inner_layer.trainable = False
        else:
            if layer.name.startswith("block5") or layer.name.startswith("block4"):
                layer.trainable = True
            elif layer.name.startswith("block"):
                layer.trainable = False

    model.compile(
        optimizer=Adam(learning_rate=1e-5), # Lower learning rate for fine-tuning
        loss="binary_crossentropy",
        metrics=["accuracy"]
    )
    return model

def predict_malware(image_array: np.ndarray, model: Any) -> dict:
    """
    Inferences the model on a preprocessed 224x224 grayscale image.
    The grayscale image is duplicated across 3 channels for VGG16 compatibility.
    """
    tf, *_ = _keras_components()

    # Ensure shape is (224, 224)
    if len(image_array.shape) == 2:
        # Convert 1 channel to 3 channels by stacking
        image_array = np.stack((image_array,)*3, axis=-1)
    
    # Expand dims to represent batch size of 1
    input_tensor = np.expand_dims(image_array, axis=0)
    
    # Preprocess input matching VGG16 requirements
    input_tensor = tf.keras.applications.vgg16.preprocess_input(input_tensor)
    
    prediction = model.predict(input_tensor)[0][0]
    
    return {
        "confidence": float(prediction),
        "classification": "Malicious" if prediction > 0.5 else "Benign"
    }

def get_model_name() -> str:
    return "piomdf_vgg16_transfer"
