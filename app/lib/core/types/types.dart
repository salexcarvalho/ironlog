/// Type aliases used across the app.
library;

import 'package:dartz/dartz.dart';

import '../errors/failures.dart';

/// Standard Either type for use case results.
typedef FailureOr<T> = Either<Failure, T>;

/// Unit type for void returns.
typedef Unit = void;

/// Callback with no arguments.
typedef VoidCallback = void Function();

/// Callback with one argument.
typedef ValueCallback<T> = void Function(T value);
